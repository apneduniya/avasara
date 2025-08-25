import typing as t

from app.models.repository.chat import ChatSchema
from app.core.logging import logger


def generate_llm_message(chat_history: t.List[ChatSchema]) -> t.List[t.Dict[str, t.Any]]:
    """
    Convert chat history into a format suitable for LLM processing.
    
    This function transforms a list of ChatSchema objects into a list of message dictionaries
    that follow the standard LLM message format with 'role' and 'content' fields.
    
    Args:
        chat_history (List[ChatSchema]): List of chat messages to be converted
        
    Returns:
        List[Dict[str, Any]]: List of messages in LLM format where:
            - role: Either "assistant" (for avasara_bot) or "user" (for other users)
            - content: The actual message content
            
    Example:
        >>> chat_history = [
        ...     ChatSchema(username="user1", message_content="Hello"),
        ...     ChatSchema(username="avasara_bot", message_content="Hi there!")
        ... ]
        >>> messages = generate_llm_message(chat_history)
        >>> print(messages)
        [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there!"}
        ]
    """
    logger.debug(f"LLMMessage: Converting {len(chat_history)} chat messages to LLM format")
    
    if not chat_history:
        logger.warning("LLMMessage: Empty chat history provided")
        return []
    
    messages = []
    assistant_count = 0
    user_count = 0
    
    try:
        for i, chat in enumerate(chat_history):
            if not chat.message_content or not chat.message_content.strip():
                logger.warning(f"LLMMessage: Empty message content found at index {i}, skipping")
                continue
                
            if chat.username == "avasara_bot":
                messages.append({"role": "assistant", "content": chat.message_content})
                assistant_count += 1
            else:
                messages.append({"role": "user", "content": chat.message_content})
                user_count += 1

        messages.reverse()
        logger.debug(f"LLMMessage: Successfully converted {len(messages)} messages ({user_count} user, {assistant_count} assistant)")
        return messages
    except Exception as e:
        logger.error(f"LLMMessage: Error converting chat history to LLM format: {e}", exc_info=True)
        return []

