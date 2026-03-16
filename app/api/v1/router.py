from fastapi import APIRouter
from app.api.v1.endpoints import quiz, ingestion

api_router = APIRouter()

api_router.include_router(quiz.router, prefix="/quiz", tags=["quiz"])
api_router.include_router(ingestion.router, prefix="/ingestion", tags=["ingestion"])
