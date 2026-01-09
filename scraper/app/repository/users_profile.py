from typing import Optional
from sqlalchemy import select
from models.users_profile import UserProfileOrm
from repository.core.repository import GenericRepository

class UsersProfileRepository(GenericRepository[UserProfileOrm]):
    def __init__(self):
        super().__init__(UserProfileOrm)
