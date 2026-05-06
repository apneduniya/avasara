from contextlib import AsyncExitStack

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.repository.base import GenericRepository
from infra.postgres.session import get_db_session
from shared.constants.timestamp import utc_now
from shared.models.user_poke_credential import UserPokeCredentialOrm


class UserPokeCredentialRepository(GenericRepository[UserPokeCredentialOrm]):
    def __init__(self):
        super().__init__(UserPokeCredentialOrm)
        logger.debug("Initialized UserPokeCredentialRepository")

    async def get_by_user_id(
        self, user_id: str, session: AsyncSession | None = None
    ) -> UserPokeCredentialOrm | None:
        stmt = select(UserPokeCredentialOrm).where(UserPokeCredentialOrm.user_id == user_id)
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()

    async def get_active_by_user_id(
        self, user_id: str, session: AsyncSession | None = None
    ) -> UserPokeCredentialOrm | None:
        stmt = select(UserPokeCredentialOrm).where(
            UserPokeCredentialOrm.user_id == user_id,
            UserPokeCredentialOrm.status == "active",
        )
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            return (await s.execute(stmt)).scalar_one_or_none()

    async def upsert_active(
        self,
        *,
        user_id: str,
        encrypted_api_key: str,
        key_hint: str,
        session: AsyncSession | None = None,
    ) -> UserPokeCredentialOrm:
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            credential = await self.get_by_user_id(user_id, session=s)
            if credential is None:
                credential = UserPokeCredentialOrm(
                    user_id=user_id,
                    encrypted_api_key=encrypted_api_key,
                    key_hint=key_hint,
                    status="active",
                    last_verified_at=utc_now(),
                    last_error=None,
                )
            else:
                setattr(credential, 'encrypted_api_key', encrypted_api_key)
                setattr(credential, 'key_hint', key_hint)
                setattr(credential, 'status', "active")
                setattr(credential, 'last_verified_at', utc_now())
                setattr(credential, 'last_error', None)
            s.add(credential)
            await s.flush()
            return credential

    async def mark_revoked(self, user_id: str, session: AsyncSession | None = None) -> UserPokeCredentialOrm | None:
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            credential = await self.get_by_user_id(user_id, session=s)
            if credential is None:
                return None
            setattr(credential, 'status', "revoked")
            setattr(credential, 'last_error', None)
            s.add(credential)
            await s.flush()
            return credential

    async def mark_error(
        self, user_id: str, last_error: str, session: AsyncSession | None = None
    ) -> UserPokeCredentialOrm | None:
        async with AsyncExitStack() as stack:
            s = session or await stack.enter_async_context(get_db_session())
            credential = await self.get_by_user_id(user_id, session=s)
            if credential is None:
                return None
            setattr(credential, 'status', "error")
            setattr(credential, 'last_error', last_error)
            s.add(credential)
            await s.flush()
            return credential
