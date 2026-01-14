import typing as t

from aiogram import BaseMiddleware
from aiogram import types

from app.helpers.logs import log_bot_incomming_message, log_bot_outgoing_message
from app.core.logging import logger


class AutoAnswerMiddleware(BaseMiddleware):
    """
    Middleware that sends responses from handlers to users.
    Logs incoming and outgoing messages for debugging.
    """

    async def __call__(
        self,
        handler: t.Callable[[types.TelegramObject, t.Dict[str, t.Any]], t.Awaitable[t.Any]],
        event: types.TelegramObject,
        data: t.Dict[str, t.Any],
    ) -> t.Any:
        # If it's not a message (e.g. CallbackQuery), just pass through
        if not isinstance(event, types.Message):
            return await handler(event, data)

        message = event
        log_bot_incomming_message(message)

        result = await handler(event, data)

        log_bot_outgoing_message(message, result)

        if result is not None:
            if isinstance(result, list):
                for item in result:
                    # Skip empty strings - Telegram rejects them
                    if item and item.strip():
                        await message.answer(text=item, disable_web_page_preview=False)
            else:
                # Only send if not empty
                if result and str(result).strip():
                    await message.answer(text=result, disable_web_page_preview=False)
            
            return None
