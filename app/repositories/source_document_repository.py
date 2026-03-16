from sqlalchemy.ext.asyncio import AsyncSession
from app.models.source_document import SourceDocument
from app.repositories.base import BaseRepository

class SourceDocumentRepository(BaseRepository[SourceDocument]):
    def __init__(self, db: AsyncSession):
        super().__init__(SourceDocument, db)
