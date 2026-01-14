from abc import ABC, abstractmethod
from typing import Generic, TypeVar, List
from contextlib import AsyncExitStack

from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from shared.models.core.base import BaseOrm
from shared.models.core.pageable import PageRequestSchema
from infra.postgres.session import get_db_session
from app.core.logging import logger


T = TypeVar('T', bound=BaseOrm)


class BaseRepository(ABC, Generic[T]):
    """Abstract base class defining the contract for all repositories"""
    @abstractmethod
    async def save(self, entity: T) -> T:
        pass

    @abstractmethod
    async def delete(self, entity: T) -> None:
        pass

    @abstractmethod
    async def get_by_id(self, id: int) -> T | None:
        pass

    @abstractmethod
    async def delete_by_id(self, entity_id: int) -> None:
        pass

    @abstractmethod
    async def get_by_ids(self, ids: List[int]) -> List[T]:
        pass

    @abstractmethod
    async def get_paged_items(self, pageable: PageRequestSchema, params: dict) -> tuple[List[T], int]:
        pass


class GenericRepository(BaseRepository[T]):
    """Generic implementation of the repository pattern"""
    
    def __init__(self, model: type[T]):
        """
        Initialize the repository with the given model.

        :param model: The SQLAlchemy model class to be used by the repository.
        """
        self._model = model
        logger.debug(f"Initialized GenericRepository for model: {model.__name__}")

    async def save(self, entity: T, session: AsyncSession | None = None) -> T:
        """Save the given entity."""
        logger.debug(f"Saving entity of type: {self._model.__name__}")
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            s.add(entity)
            await s.flush()
            return entity

    async def save_multiple(self, entities: List[T], session: AsyncSession | None = None) -> List[T]:
        """Save a list of entities."""
        logger.debug(f"Saving {len(entities)} entities of type {self._model.__name__}")
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            s.add_all(entities)
            await s.flush()
            return entities

    async def delete(self, entity: T, session: AsyncSession | None = None) -> None:
        """Delete the given entity."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            await s.delete(entity)
            await s.flush()

    async def get_by_id(self, id: int, session: AsyncSession | None = None) -> T | None:
        """Retrieve an entity by its ID."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            relationships = [rel.key for rel in self._model.__mapper__.relationships]
            query = select(self._model).filter_by(id=id)
            for rel in relationships:
                rel_obj = self._model.__mapper__.relationships[rel]
                if rel_obj.direction.name in ['ONETOMANY', 'MANYTOMANY']:
                    query = query.options(selectinload(getattr(self._model, rel)))
                else:
                    query = query.options(joinedload(getattr(self._model, rel)))
            result = await s.execute(query)
            return result.scalar_one_or_none()

    async def delete_by_id(self, entity_id: int, session: AsyncSession | None = None) -> None:
        """Delete an entity by its ID."""
        logger.debug(f"Deleting entity of type {self._model.__name__} with ID: {entity_id}")
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            await s.execute(delete(self._model).filter_by(id=entity_id))
            await s.flush()

    async def get_by_ids(self, ids: List[int], session: AsyncSession | None = None) -> List[T]:
        """Retrieve entities by their IDs."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            relationships = [rel.key for rel in self._model.__mapper__.relationships]
            query = select(self._model).filter(self._model.id.in_(ids))
            for rel in relationships:
                rel_obj = self._model.__mapper__.relationships[rel]
                if rel_obj.direction.name in ['ONETOMANY', 'MANYTOMANY']:
                    query = query.options(selectinload(getattr(self._model, rel)))
                else:
                    query = query.options(joinedload(getattr(self._model, rel)))
            result = await s.execute(query)
            return list(result.scalars().all())

    async def get_paged_items(self, pageable: PageRequestSchema, params: dict, session: AsyncSession | None = None) -> tuple[List[T], int]:
        """Retrieve a paginated list of entities."""
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            count_query = select(func.count()).select_from(self._model).filter_by(**params)
            total_count = (await s.execute(count_query)).scalar() or 0
            
            data = []
            if total_count > 0:
                sort_column = getattr(self._model, pageable.sort or 'created_at')
                query = (
                    select(self._model)
                    .filter_by(**params)
                    .order_by(pageable.sql_sort(sort_column))
                    .limit(pageable.size)
                    .offset(pageable.offset)
                )
                result = await s.execute(query)
                data = list(result.scalars().all())
            return data, total_count
