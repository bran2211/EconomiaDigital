from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.repositories.base import BaseRepository


class BaseRepositoryImpl(BaseRepository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, id: int):
        pass

    async def create(self, entity):
        pass

    async def update(self, entity):
        pass

    async def delete(self, id: int) -> bool:
        pass