from fastapi import APIRouter, Depends, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.ingestion_service import IngestionService
from app.repositories import SourceDocumentRepository
from app.schemas.ingestion import IngestResponse, GenerateResponse, DocumentListResponse
from app.tasks.quiz_tasks import generate_quiz_background
from app.core.exceptions import ResourceNotFoundException

router = APIRouter()

@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(db: AsyncSession = Depends(get_db)):
    """
    Role: Discovery.
    Returns all uploaded source documents.
    """
    repo = SourceDocumentRepository(db)
    docs = await repo.get_all()
    return DocumentListResponse(documents=docs)

@router.post("/ingest", response_model=IngestResponse)
async def ingest_content(file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    """
    Role: Content Intake.
    Uploads PDF, extracts text, and categorizes into chunks.
    """
    service = IngestionService(db)
    result = await service.handle_upload_and_ingest(file)
    return IngestResponse(**result)

@router.post("/generate-quiz/{source_id}", response_model=GenerateResponse)
async def generate_quiz(source_id: int, db: AsyncSession = Depends(get_db)):
    """
    Role: Knowledge Expansion.
    Triggers the Celery task to create questions in the background.
    """
    repo = SourceDocumentRepository(db)
    source = await repo.get(source_id)
    if not source:
        raise ResourceNotFoundException(f"Source document {source_id} was not found")

    task = generate_quiz_background.delay(source_id)
    
    return GenerateResponse(
        source_id=source_id, 
        task_id=str(task.id)
    )
