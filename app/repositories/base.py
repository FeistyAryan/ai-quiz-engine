from typing import Any, Dict, Generic, Optional, Type, TypeVar, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.base_model import Base

ModelType = TypeVar("ModelType", bound=Base)

class BaseRepository(Generic[ModelType]):
    def __init__(self, model: Type[ModelType], db: AsyncSession):
        self.model = model
        self.db = db

    async def get(self, id: Any) -> Optional[ModelType]:
        query = select(self.model).where(self.model.id == id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_all(self) -> List[ModelType]:
        query = select(self.model).order_by(self.model.id.desc())
        result = await self.db.execute(query)
        return result.scalars().all()

    async def create(self, obj_in_data: Dict[str, Any], raise_on_error: bool = True) -> Optional[ModelType]:
        db_obj = self.model(**obj_in_data)
        try:
            self.db.add(db_obj)
            await self.db.flush()
            await self.db.refresh(db_obj)
            return db_obj
        except Exception as e:
            if raise_on_error:
                raise e
            await self.db.rollback()
            return None
