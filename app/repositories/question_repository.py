from typing import List, Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.question import Question
from app.models.chunk import Chunk
from app.models.enums import DifficultyLevel, QuestionType
from app.repositories.base import BaseRepository

class QuestionRepository(BaseRepository[Question]):
    def __init__(self, db: AsyncSession):
        super().__init__(Question, db)

    async def get_random_by_type(
        self,
        source_id: int,
        q_type: QuestionType,
        difficulty: DifficultyLevel,
        topic: Optional[str] = None,
        limit: int = 2
    ) -> List[Question]:
        query = select(self.model).join(Chunk).where(
            Chunk.source_document_id == source_id,
            self.model.question_type == q_type,
            self.model.difficulty == difficulty
        )
        if topic:
            query = query.where(Chunk.topic.ilike(f"%{topic}%"))
        query = query.order_by(func.random()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_difficulty_by_id(self, question_id: int) -> DifficultyLevel:
        query = select(self.model.difficulty).where(self.model.id == question_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none() or DifficultyLevel.EASY

    async def get_any_random(
        self,
        source_id: int,
        difficulty: DifficultyLevel,
        topic: Optional[str] = None,
        limit: int = 6
    ) -> List[Question]:
        query = select(self.model).join(Chunk).where(
            Chunk.source_document_id == source_id,
            self.model.difficulty == difficulty
        )
        if topic:
            query = query.where(Chunk.topic.ilike(f"%{topic}%"))
        query = query.order_by(func.random()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())
