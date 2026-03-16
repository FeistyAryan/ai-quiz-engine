import fitz  # PyMuPDF
import os
import re
import time
import shutil
from fastapi import UploadFile
from typing import Dict, List, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories import SourceDocumentRepository, ChunkRepository
from app.services.llm_service import LLMService
from app.core.exceptions import IngestionException, ResourceNotFoundException

class IngestionService:

    UPLOAD_DIR = "uploads"

    def __init__(self, db: AsyncSession):
        self.db = db
        self.doc_repo = SourceDocumentRepository(db)
        self.chunk_repo = ChunkRepository(db)
        self.llm_service = LLMService()

    async def handle_upload_and_ingest(self, file: UploadFile) -> Dict[str, Any]:
        os.makedirs(self.UPLOAD_DIR, exist_ok=True)
        
        
        original_filename = file.filename
        unique_filename = f"{int(time.time())}_{original_filename}"
        file_path = os.path.join(self.UPLOAD_DIR, unique_filename)
        
        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            raw_text = self._extract_text(file_path)
            metadata = self._parse_metadata(raw_text)
            
            doc = await self.doc_repo.create({
                "file_name": original_filename,
                "file_path": file_path,
                "file_size": os.path.getsize(file_path),
                "grade": metadata.get("grade"),
                "subject": metadata.get("subject")
            })
            
            blocks = re.findall(
                r"(\d+\.\s+\((?:MCQ|Fill|True/False)\).+?Answer:\s*.+?)(?=\d+\.\s+\((?:MCQ|Fill|True/False)\)|$)", 
                raw_text, re.DOTALL | re.IGNORECASE
            )
            if not blocks: blocks = [raw_text]

            available_topics = metadata.get("available_topics", [])
            subject = metadata.get("subject", "General")
            assigned_topics = await self.llm_service.categorize_blocks(blocks, available_topics, subject)
            
            for i, (block_text, topic) in enumerate(zip(blocks, assigned_topics), start=1):
                await self.chunk_repo.create({
                    "source_document_id": doc.id,
                    "chunk_number": i,
                    "topic": topic,
                    "text": block_text.strip()
                })
            
            await self.db.commit()
            
            return {
                "document_id": doc.id,
                "subject": doc.subject,
                "grade": doc.grade,
                "chunks_created": len(blocks),
                "topics": available_topics
            }
            
        except Exception as e:
            await self.db.rollback()
            if os.path.exists(file_path): os.remove(file_path)
            raise IngestionException(f"Failed to ingest content: {str(e)}")

    def _extract_text(self, file_path: str) -> str:
        text = ""
        with fitz.open(file_path) as doc:
            for page in doc: text += page.get_text()
        return text

    def _parse_metadata(self, text: str) -> Dict[str, Any]:
        meta = {}
        header = re.search(r"Grade\s+(\d+)\s+([^\n\r]+)", text, re.IGNORECASE)
        if header:
            meta["grade"] = int(header.group(1))
            meta["subject"] = header.group(2).strip(" –-")
        topic_line = re.search(r"Topic:\s*(.*)", text, re.IGNORECASE)
        if topic_line:
            full_topic_str = topic_line.group(1).strip()
            meta["available_topics"] = [t.strip() for t in re.split(r",|and", full_topic_str) if t.strip()]
        return meta
