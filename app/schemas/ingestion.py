from pydantic import BaseModel
from typing import List, Optional

class IngestResponse(BaseModel):
    document_id: int
    subject: Optional[str] = None
    grade: Optional[int] = None
    chunks_created: int
    topics: List[str]

class DocumentInfo(BaseModel):
    id: int
    file_name: str
    subject: Optional[str] = None
    grade: Optional[int] = None

    class Config:
        from_attributes = True

class DocumentListResponse(BaseModel):
    documents: List[DocumentInfo]

class GenerateResponse(BaseModel):
    source_id: int
    task_id: str
    message: str = "Quiz generation started in the background"
    status: str = "processing"
