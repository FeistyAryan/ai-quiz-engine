from typing import List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.chunk import Chunk
from app.repositories.base import BaseRepository

class ChunkRepository(BaseRepository[Chunk]):
    def __init__(self, db: AsyncSession):
        super().__init__(Chunk, db)

    async def get_unique_topics(self) -> List[str]:
        query = select(func.distinct(self.model.topic))
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_by_source_id(self, source_id: int) -> List[Chunk]:
        query = select(self.model).where(self.model.source_document_id == source_id)
        result = await self.db.execute(query)
        return list(result.scalars().all())
