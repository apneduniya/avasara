from typing import cast, Any, Callable, Dict, Awaitable

from aiogram import BaseMiddleware
from aiogram import types

from app.helpers.logs import log_bot_incomming_message, log_bot_outgoing_message


class AutoAnswerMiddleware(BaseMiddleware):
    """
    Middleware that sends responses from handlers to users.
    Logs incoming and outgoing messages for debugging.
    """

    async def __call__(
        self,
        handler: Callable[[types.TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: types.TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        # Get the message object from the event (Message or CallbackQuery)
        message = None
        if isinstance(event, types.Message):
            message = event
        elif isinstance(event, types.CallbackQuery):
            message = event.message
        
        if message is None:
            return await handler(event, data)

        log_bot_incomming_message(cast(types.Message, message))

        result = await handler(event, data)

        log_bot_outgoing_message(cast(types.Message, message), result)

        if result is not None:
            if isinstance(result, list):
                for item in result:
                    # Skip empty strings - Telegram rejects them
                    if item and str(item).strip():
                        await message.answer(text=str(item), disable_web_page_preview=False)
            else:
                # Only send if not empty
                if result and str(result).strip():
                    await message.answer(text=str(result), disable_web_page_preview=False)
            
            return None
        
        return result
