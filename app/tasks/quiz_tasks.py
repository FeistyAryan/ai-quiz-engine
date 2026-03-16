import asyncio

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.celery_app import celery_app
from app.core.config import settings
from app.services.quiz_generation_service import QuizGenerationService

@celery_app.task(name="app.tasks.quiz_tasks.generate_quiz_background")
def generate_quiz_background(source_id: int):
    """
    Celery task to generate a quiz in the background.
    """
    async def run_task():
        # Task-local engine/session prevents cross-loop connection reuse.
        engine = create_async_engine(
            settings.DATABASE_URL,
            poolclass=NullPool,
        )
        session_factory = async_sessionmaker(
            bind=engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autocommit=False,
            autoflush=False,
        )
        try:
            async with session_factory() as db:
                service = QuizGenerationService(db)
                try:
                    count = await service.generate_questions_for_source(source_id)
                    print(f"CELERY: Successfully generated {count} questions for source {source_id}")
                    return count
                except Exception as e:
                    print(f"CELERY ERROR: Failed for source {source_id}: {str(e)}")
                    raise e
        finally:
            await engine.dispose()

    return asyncio.run(run_task())
