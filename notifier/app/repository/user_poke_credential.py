"""
Poke credential repository for the notifier.
"""

import logging
from typing import Optional

from sqlalchemy import select

from infra.postgres import get_db_session
from shared.models.user_poke_credential import UserPokeCredentialOrm

logger = logging.getLogger(__name__)


class UserPokeCredentialRepository:
    async def get_active_by_user_id(self, user_id: str) -> Optional[UserPokeCredentialOrm]:
        async with get_db_session() as session:
            stmt = select(UserPokeCredentialOrm).where(
                UserPokeCredentialOrm.user_id == user_id,
                UserPokeCredentialOrm.status == "active",
            )
            result = await session.execute(stmt)
            return result.scalar_one_or_none()

    async def mark_error(self, user_id: str, last_error: str) -> None:
        async with get_db_session() as session:
            stmt = select(UserPokeCredentialOrm).where(UserPokeCredentialOrm.user_id == user_id)
            result = await session.execute(stmt)
            credential = result.scalar_one_or_none()
            if credential is None:
                return
            setattr(credential, 'status', "error")
            setattr(credential, 'last_error', last_error[:1000])
            session.add(credential)
            await session.flush()
