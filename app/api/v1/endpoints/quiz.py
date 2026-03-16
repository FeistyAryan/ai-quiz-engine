from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.db.session import get_db
from app.services.quiz_service import QuizService
from app.repositories import ChunkRepository
from app.schemas.quiz import QuizResponse, BatchAnswerSubmit, BatchAnswerResponse, TopicResponse
from app.models.enums import DifficultyLevel

router = APIRouter()

@router.get("/topics", response_model=TopicResponse)
async def get_topics(db: AsyncSession = Depends(get_db)):
    """
    Role: Discovery. 
    Returns all unique topics found in the processed PDFs.
    """
    repo = ChunkRepository(db)
    topics = await repo.get_unique_topics()
    return TopicResponse(topics=topics)

@router.get("/{source_id}", response_model=QuizResponse)
async def get_quiz(
    source_id: int,
    topic: Optional[str] = Query(None, description="Filter by specific topic"),
    difficulty: DifficultyLevel = Query(DifficultyLevel.EASY, description="Select quiz difficulty"),
    db: AsyncSession = Depends(get_db)
):
    """
    Role: Retrieval.
    Fetches a balanced batch of 6 questions (2 MCQ, 2 T/F, 2 Fill) 
    for a specific document and difficulty.
    """
    service = QuizService(db)
    quiz = await service.get_quiz_batch(
        source_id=source_id, 
        topic=topic,
        forced_difficulty=difficulty
    )
    return QuizResponse(**quiz)

@router.post("/submit-batch", response_model=BatchAnswerResponse)
async def submit_quiz_batch(
    data: BatchAnswerSubmit,
    db: AsyncSession = Depends(get_db)
):
    """
    Role: Evaluation & Adaptation.
    Grades answers and returns the score.
    """
    service = QuizService(db)
    result = await service.submit_answers(
        student_id=data.student_id, 
        answers=[a.model_dump() for a in data.answers]
    )
    return BatchAnswerResponse(**result)
