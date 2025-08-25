from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.service.chat.data import ChatService
from app.types.base import BackendAPIResponse
from app.models.repository.chat import ChatSchema, RequestSaveMessage, ChatOrm

chat_router = APIRouter()


@cbv(chat_router)
class ChatController:
    def __init__(self):
        self.chat_service = ChatService()

    @chat_router.post("/save-message", response_model=BackendAPIResponse[ChatSchema])
    async def save_message(self, message: RequestSaveMessage):
        """
        Save a new chat message to the database.
        """
        logger.info(f"Received save message request for chat_id: {message.chat_id}, user_id: {message.user_id}")
        logger.debug(f"Message details - username: {message.username}, message_id: {message.message_id}, chat_type: {message.chat_type}")
        logger.debug(f"Message content preview: {message.message_content[:100]}{'...' if len(message.message_content) > 100 else ''}")
        
        try:
            chat = ChatSchema(
                chat_id=message.chat_id,
                user_id=message.user_id,
                username=message.username,
                message_id=message.message_id,
                message_content=message.message_content,
                chat_type=message.chat_type,
                media=message.media
            )
            chat_orm: ChatOrm = chat.to_orm() # from pydantic to sqlalchemy
            logger.debug("Successfully converted chat schema to ORM")

            data = await self.chat_service.save_message(chat_orm)
            logger.info(f"Message saved successfully with ID: {data.id} for chat_id: {message.chat_id}")
            
            return BackendAPIResponse(
                success=True,
                message="Message saved successfully",
                data=data
            )
        except Exception as e:
            logger.error(f"Error saving message for chat_id {message.chat_id}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
