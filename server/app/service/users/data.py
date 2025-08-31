from typing import List

from app.types.contract import UserProfile


class UsersService:
    """
    Service for managing users data.
    """
    
    def __init__(self):
        ...

    async def get_users_by_skill(self, skill: str) -> List[UserProfile]:
        """
        Get users by skill.
        """
        return await self.smart_contract_service.get_users_by_skill(skill)


