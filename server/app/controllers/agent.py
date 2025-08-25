from typing import Optional
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi_restful.cbv import cbv

from app.core.logging import logger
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
    async def ask_question(self, request: RequestAgentAskQuestion):
        """
        Ask a question to the agent.
        """
        logger.info(f"Agent question request received for chat_id: {request.chat_id}")
        logger.debug(f"Question content: {request.question[:100]}{'...' if len(request.question) > 100 else ''}")
        
        try:
            # Get chat history
            logger.debug(f"Retrieving chat history for chat_id: {request.chat_id}")
            chat_history = await self.chat_service.get_paged_chats_by_chat_id(request.chat_id, self.pageable)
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
        except ValueError as e:
            logger.warning(f"Validation error in ask_question for chat_id {request.chat_id}: {e}")
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            logger.error(f"Unexpected error asking question for chat_id {request.chat_id}: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=str(e))
