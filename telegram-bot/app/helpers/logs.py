from aiogram import types

from app.core.logging import logger


def log_bot_incomming_message(message: types.Message):
    """Log incoming message from user"""
    user_id = message.from_user.id if message.from_user else None
    username = message.from_user.username if message.from_user else None
    logger.info(
        ">>> User[%s|%s:@%s]: %r",
        message.chat.id,
        user_id,
        username,
        message.text,
    )


def log_bot_outgoing_message(message: types.Message, answer: str):
    """Log outgoing message from bot"""
    user_id = message.from_user.id if message.from_user else None
    username = message.from_user.username if message.from_user else None
    logger.info(
        "<<< User[%s|%s:@%s]: %r",
        message.chat.id,
        user_id,
        username,
        answer,
    )