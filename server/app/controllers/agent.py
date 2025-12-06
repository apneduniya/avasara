from typing import Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi_restful.cbv import cbv

from app.core.logging import logger
from app.core.auth import get_current_user_id
from app.models.core.pageable import PageRequestSchema
from app.models.repository.chat import ChatSchema
from app.service.chat.data import ChatService
from app.config.settings import config
from app.service.core.llm import LLM
from app.static.default import DEFAULT_LLM_MODEL
from app.types.base import BackendAPIResponse
from app.models.agent.chat import RequestAgentAskQuestion
from app.helpers.chat.llm_message import generate_llm_message
from app.static.prompts.ask_question import SYSTEM_PROMPT


agent_router = APIRouter()


@cbv(agent_router)
class AgentController:
    def __init__(self):
        self.chat_service = ChatService()
        self.llm = LLM(model=DEFAULT_LLM_MODEL)
        self.pageable = PageRequestSchema(page=1, size=10, sort='created_at', direction='DESC')

    @agent_router.post("/ask-question", response_model=BackendAPIResponse[str])
    async def ask_question(
        self,
        request: RequestAgentAskQuestion,
        authenticated_user_id: str = Depends(get_current_user_id)
    ):
        """
        Ask a question to the agent.
        
        Requires authentication. Users can only ask questions for chats they own.
        """
        logger.info(f"Agent question request received for chat_id: {request.chat_id} from authenticated user: {authenticated_user_id}")
        logger.debug(f"Question content: {request.question[:100]}{'...' if len(request.question) > 100 else ''}")
        
        try:
            # Get chat history to verify ownership
            logger.debug(f"Retrieving chat history for chat_id: {request.chat_id}")
            chat_history = await self.chat_service.get_paged_chats_by_chat_id(request.chat_id, self.pageable)
            
            # Verify that the chat belongs to the authenticated user
            # Check if any message in the chat history belongs to the user
            # Note: chat_id in Telegram context might be the user's chat_id, so we verify via user_id
            if chat_history.data:
                # Get the user_id from the first message to verify ownership
                # In Telegram, chat_id for private chats equals user_id
                # But we should verify via the actual user_id field in messages
                first_message_user_id = str(chat_history.data[0].user_id)
                # Also check if chat_id matches authenticated_user_id (for Telegram private chats)
                chat_id_str = str(request.chat_id)
                
                # Allow if chat_id matches user_id OR if any message belongs to the user
                # This handles both Telegram private chats (chat_id = user_id) and group chats
                if chat_id_str != authenticated_user_id and first_message_user_id != authenticated_user_id:
                    # Check if authenticated_user_id appears in any message
                    user_owns_chat = any(str(msg.user_id) == authenticated_user_id for msg in chat_history.data)
                    if not user_owns_chat:
                        logger.warning(f"User {authenticated_user_id} attempted to access chat {request.chat_id} they don't own")
                        raise HTTPException(
                            status_code=403,
                            detail="You can only ask questions for your own chats"
                        )
            
            messages = generate_llm_message(chat_history.data)
            logger.debug(f"Generated {len(messages)} messages from chat history")

            # Add system prompt to the messages
            prompt = SYSTEM_PROMPT.format(current_date_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            messages.insert(0, {"role": "system", "content": prompt})

            # Add user question to the messages
            question = request.question
            messages.append({"role": "user", "content": question})
            logger.debug(f"Prepared {len(messages)} messages for LLM completion")

            # Get response from the LLM
            logger.info("Requesting LLM completion")
            response = await self.llm.chat_completion(messages)
            logger.info("LLM completion successful")
            logger.debug(f"LLM response length: {len(response.content)} characters")

            # Save the response to the database
            if not chat_history.data:
                logger.warning(f"No chat history found for chat_id: {request.chat_id}")
                raise ValueError("No chat history found")
                
            chat = ChatSchema(
                chat_id=request.chat_id,
                user_id=config.BOT_ID,
                username=config.BOT_USERNAME,
                message_id=int(chat_history.data[-1].message_id)+1,
                message_content=response.content,
                chat_type=chat_history.data[-1].chat_type,
                media=None
            )
            
            logger.debug(f"Saving agent response to database for chat_id: {request.chat_id}")
            await self.chat_service.save_message(chat.to_orm())
            logger.info(f"Agent question processed successfully for chat_id: {request.chat_id}")
            
            return BackendAPIResponse(success=True, message="Question asked successfully", data=response.content)
        except HTTPException:
            raise
        except ValueError as e:
            logger.warning(f"Validation error in ask_question for chat_id {request.chat_id}: {e}")
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            logger.error(f"Unexpected error asking question for chat_id {request.chat_id}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
