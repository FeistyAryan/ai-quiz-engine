from typing import List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.student_answer import StudentAnswer
from app.repositories.base import BaseRepository

class StudentAnswerRepository(BaseRepository[StudentAnswer]):
    def __init__(self, db: AsyncSession):
        super().__init__(StudentAnswer, db)

    async def get_last_n_answers(self, student_id: str, n: int = 2) -> List[StudentAnswer]:
        query = (
            select(self.model)
            .where(self.model.student_id == student_id)
            .order_by(self.model.id.desc())
            .limit(n)
        )
        result = await self.db.execute(query)
        return list(reversed(result.scalars().all()))
