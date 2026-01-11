from abc import ABC, abstractmethod
from typing import Generic, TypeVar, List, Optional
from contextlib import asynccontextmanager

from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, selectinload

from shared.models.core.base import BaseOrm
from shared.models.core.pageable import PageRequestSchema
from infra.postgres.session import get_db_session
from core.logging import logger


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
    async def get_by_id(self, id: int) -> Optional[T]:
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

    async def save(self, entity: T, session: Optional[AsyncSession] = None) -> T:
        """
        Save the given entity to the database.

        :param entity: The entity to be saved.
        :param session: Optional database session. If not provided, a new session will be created.
        :return: The saved entity.
        """
        logger.debug(f"Saving entity of type: {self._model.__name__}")
        
        if session is not None:
            # Use provided session
            try:
                session.add(entity)
                await session.flush()
                logger.debug(f"Successfully saved entity with ID: {entity.id}")
                return entity
            except Exception as e:
                logger.error(f"Error saving entity of type {self._model.__name__}: {e}", exc_info=True)
                raise
        else:
            # Create new session (backward compatibility)
            try:
                async with get_db_session() as session:
                    session.add(entity)
                    await session.flush()
                    await session.commit()
                    logger.debug(f"Successfully saved entity with ID: {entity.id}")
                    return entity
            except Exception as e:
                logger.error(f"Error saving entity of type {self._model.__name__}: {e}", exc_info=True)
                raise

    async def save_multiple(self, entities: List[T], session: Optional[AsyncSession] = None) -> List[T]:
        """
        Save a list of entities to the database.

        :param entities: The list of entities to be saved.
        :param session: Optional database session. If not provided, a new session will be created.
        """
        logger.debug(f"Saving {len(entities)} entities of type {self._model.__name__}")
        
        if session is not None:
            try:
                session.add_all(entities)
                await session.flush()
                logger.debug(f"Successfully saved {len(entities)} entities of type {self._model.__name__}")
                return entities
            except Exception as e:
                logger.error(f"Error saving entities of type {self._model.__name__}: {e}", exc_info=True)
                raise
        else:
            try:
                async with get_db_session() as session:
                    session.add_all(entities)
                    await session.flush()
                    await session.commit()
                    logger.debug(f"Successfully saved {len(entities)} entities of type {self._model.__name__}")
                    return entities
            except Exception as e:
                logger.error(f"Error saving entities of type {self._model.__name__}: {e}", exc_info=True)
                raise

    async def delete(self, entity: T, session: Optional[AsyncSession] = None) -> None:
        """
        Delete the given entity from the database.

        :param entity: The entity to be deleted.
        :param session: Optional database session. If not provided, a new session will be created.
        """
        if session is not None:
            await session.delete(entity)
            await session.flush()
        else:
            async with get_db_session() as session:
                await session.delete(entity)
                await session.flush()
                await session.commit()

    async def get_by_id(self, id: int, session: Optional[AsyncSession] = None) -> Optional[T]:
        """
        Retrieve an entity by its ID.

        :param id: The ID of the entity to be retrieved.
        :param session: Optional database session. If not provided, a new session will be created.
        :return: The entity with the given ID, or None if not found.
        """
        if session is not None:
            # Use provided session
            relationships = [rel.key for rel in self._model.__mapper__.relationships]
            query = select(self._model).filter_by(id=id)
            for rel in relationships:
                if rel in self._model.__mapper__.relationships:
                    rel_obj = self._model.__mapper__.relationships[rel]
                    if rel_obj.direction.name in ['ONETOMANY', 'MANYTOMANY']:
                        query = query.options(selectinload(getattr(self._model, rel)))
                    else:
                        query = query.options(joinedload(getattr(self._model, rel)))
            result = await session.execute(query)
            return result.scalar_one_or_none()
        
        async with get_db_session() as session:
            # Get all relationships that need to be loaded
            relationships = [rel.key for rel in self._model.__mapper__.relationships]
            
            # Build the query with appropriate loading strategies
            query = select(self._model).filter_by(id=id)
            for rel in relationships:
                # Use joinedload for one-to-one or many-to-one
                # Use selectinload for one-to-many or many-to-many
                if rel in self._model.__mapper__.relationships:
                    rel_obj = self._model.__mapper__.relationships[rel]
                    if rel_obj.direction.name in ['ONETOMANY', 'MANYTOMANY']:
                        query = query.options(selectinload(getattr(self._model, rel)))
                    else:
                        query = query.options(joinedload(getattr(self._model, rel)))
            
            result = await session.execute(query)
            return result.scalar_one_or_none()

    async def delete_by_id(self, entity_id: int, session: Optional[AsyncSession] = None) -> None:
        """
        Delete an entity by its ID.

        :param entity_id: The ID of the entity to be deleted.
        :param session: Optional database session. If not provided, a new session will be created.
        """
        logger.debug(f"Deleting entity of type {self._model.__name__} with ID: {entity_id}")
        
        if session is not None:
            try:
                await session.execute(
                    delete(self._model).filter_by(id=entity_id)
                )
                await session.flush()
                logger.debug(f"Successfully deleted entity with ID: {entity_id}")
            except Exception as e:
                logger.error(f"Error deleting entity of type {self._model.__name__} with ID {entity_id}: {e}", exc_info=True)
                raise
        else:
            try:
                async with get_db_session() as session:
                    await session.execute(
                        delete(self._model).filter_by(id=entity_id)
                    )
                    await session.flush()
                    await session.commit()
                    logger.debug(f"Successfully deleted entity with ID: {entity_id}")
            except Exception as e:
                logger.error(f"Error deleting entity of type {self._model.__name__} with ID {entity_id}: {e}", exc_info=True)
                raise

    async def get_by_ids(self, ids: List[int], session: Optional[AsyncSession] = None) -> List[T]:
        """
        Retrieve entities by their IDs.

        :param ids: A list of IDs of the entities to be retrieved.
        :param session: Optional database session. If not provided, a new session will be created.
        :return: A list of entities with the given IDs.
        """
        if session is not None:
            relationships = [rel.key for rel in self._model.__mapper__.relationships]
            query = select(self._model).filter(self._model.id.in_(ids))
            for rel in relationships:
                if rel in self._model.__mapper__.relationships:
                    rel_obj = self._model.__mapper__.relationships[rel]
                    if rel_obj.direction.name in ['ONETOMANY', 'MANYTOMANY']:
                        query = query.options(selectinload(getattr(self._model, rel)))
                    else:
                        query = query.options(joinedload(getattr(self._model, rel)))
            result = await session.execute(query)
            return list(result.scalars().all())
        
        async with get_db_session() as session:
            # Get all relationships that need to be loaded
            relationships = [rel.key for rel in self._model.__mapper__.relationships]
            
            # Build the query with appropriate loading strategies
            query = select(self._model).filter(self._model.id.in_(ids))
            for rel in relationships:
                if rel in self._model.__mapper__.relationships:
                    rel_obj = self._model.__mapper__.relationships[rel]
                    if rel_obj.direction.name in ['ONETOMANY', 'MANYTOMANY']:
                        query = query.options(selectinload(getattr(self._model, rel)))
                    else:
                        query = query.options(joinedload(getattr(self._model, rel)))
            
            result = await session.execute(query)
            return list(result.scalars().all())

    async def get_paged_items(self, pageable: PageRequestSchema, params: dict, session: Optional[AsyncSession] = None) -> tuple[List[T], int]:
        """
        Retrieve a paginated list of entities based on the given parameters.

        :param pageable: The pagination and sorting information.
        :param params: The filter parameters.
        :param session: Optional database session. If not provided, a new session will be created.
        :return: A tuple containing the list of entities and the total count.
        """
        if session is not None:
            count_query = select(func.count()).select_from(self._model).filter_by(**params)
            total_count = (await session.execute(count_query)).scalar()
            if total_count and total_count > 0:
                sort_column = getattr(self._model, pageable.sort or 'created_at')
                query = (
                    select(self._model)
                    .filter_by(**params)
                    .order_by(pageable.sql_sort(sort_column))
                    .limit(pageable.size)
                    .offset(pageable.offset)
                )
                result = await session.execute(query)
                data = list(result.scalars().all())
            else:
                data = []
            return data, total_count or 0
        
        async with get_db_session() as session:
            # Get total count
            count_query = select(func.count()).select_from(self._model).filter_by(**params)
            total_count = (await session.execute(count_query)).scalar()

            # Get paginated results
            if total_count and total_count > 0:
                sort_column = getattr(self._model, pageable.sort or 'created_at')
                query = (
                    select(self._model)
                    .filter_by(**params)
                    .order_by(pageable.sql_sort(sort_column))
                    .limit(pageable.size)
                    .offset(pageable.offset)
                )
                
                result = await session.execute(query)
                data = list(result.scalars().all())
            else:
                data = []

            return data, total_count or 0