import typing as t

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletion
from google import genai
from google.genai import types as genai_types
from anthropic import AsyncAnthropic

from app.core.logging import logger
from app.types.llm import LLMModelType

from app.static.llm import OpenAIModel, GeminiModel, AnthropicModel
from app.schemas.llm import LLMResponse



class LLM(t.Generic[LLMModelType]):
    """
    A generic LLM client that supports different LLM models.
    
    This class provides a unified interface for interacting with different LLM models.
    It uses type hints to ensure type safety when working with different model types.
    
    Usage:
        ```python
        # Initialize with OpenAI model
        llm = LLM(OpenAIModel.GPT_4O)
        
        # Make a chat completion request
        response = await llm.chat_completion([
            {"role": "system", "content": "You are a helpful assistant"},
            {"role": "user", "content": "Hello!"}
        ])
        ```
        
    Args:
        model (LLMModelType): The LLM model to use for completions
        
    Raises:
        ValueError: If the model type is not supported
    """
    def __init__(self, model: LLMModelType):
        self.model = model

        self.openai_client = None
        self.gemini_client = None
        self.anthropic_client = None

        self._validate_model()
        self.model._validate_env_var()

    def _validate_model(self) -> None:
        """
        Validate the model type and initialize the clients.
        """
        match self.model:
            case OpenAIModel.GPT_4O | OpenAIModel.GPT_4O_MINI:
                self.openai_client = AsyncOpenAI()
            case GeminiModel.GEMINI_1_5_PRO | GeminiModel.GEMINI_1_5_FLASH | GeminiModel.GEMINI_2_0_FLASH:
                self.gemini_client = genai.Client()
            case AnthropicModel.CLAUDE_3_5_SONNET | AnthropicModel.CLAUDE_3_7_SONNET:
                self.anthropic_client = AsyncAnthropic()
            case _:
                logger.debug(f"Unsupported model: {self.model}")
                raise ValueError(f"Unsupported model: {self.model}")

    async def chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args, **kwargs) -> LLMResponse:
        """
        Make a chat completion request to the appropriate LLM API based on the model type.
        
        Args:
            messages (List[Dict[str, Any]]): List of message dictionaries with 'role' and 'content' keys
            *args: Additional positional arguments to pass to the underlying API call
            **kwargs: Additional keyword arguments to pass to the underlying API call
            
        Returns:
            LLMResponse: Dictionary containing the API response with at least a 'content' key
            
        Raises:
            ValueError: If the model type is not supported
            Exception: If there is an error in the API call
        """
        match self.model:
            case OpenAIModel.GPT_4O | OpenAIModel.GPT_4O_MINI:
                return await self._openai_chat_completion(messages, *args, **kwargs)
            case GeminiModel.GEMINI_1_5_PRO | GeminiModel.GEMINI_1_5_FLASH | GeminiModel.GEMINI_2_0_FLASH:
                return await self._gemini_chat_completion(messages, *args, **kwargs)
            case AnthropicModel.CLAUDE_3_5_SONNET | AnthropicModel.CLAUDE_3_7_SONNET:
                return await self._anthropic_chat_completion(messages, *args, **kwargs)
            case _:
                logger.debug(f"Unsupported model: {self.model}")
                raise ValueError(f"Unsupported model: {self.model}")

    async def _openai_chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args, **kwargs) -> LLMResponse:
        """
        Make a chat completion request to OpenAI API.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            *args: Additional positional arguments
            **kwargs: Additional keyword arguments for the API call
            
        Returns:
            LLMResponse: Dictionary containing the API response with at least a 'content' key
        """
        try:
            logger.info("Making OpenAI API request")
            response: ChatCompletion = await self.openai_client.chat.completions.create(
                model=self.model.value,
                messages=messages,
                *args,
                **kwargs
            )
            
            return LLMResponse(content=response.choices[0].message.content)
            
        except Exception as e:
            logger.error(f"Error in OpenAI API call: {str(e)}")
            raise e
        
    async def _gemini_chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args, **kwargs) -> LLMResponse:
        """
        Make a chat completion request to Gemini API.
        """
        try:
            # Convert messages to Gemini format
            user_message = messages[-1]["content"]
            gemini_messages = [genai_types.Content(parts=[genai_types.Part(text=message["content"])]) for message in messages[:-1]]

            logger.info("Making Gemini API request")
            chat = await self.gemini_client.aio.chats.create(
                model=self.model.value,
                history=gemini_messages,
                *args,
                **kwargs
            )

            response = await chat.send_message(user_message)

            return LLMResponse(content=response.text)
            
        except Exception as e:
            logger.error(f"Error in Gemini API call: {str(e)}")
            raise e
        
    async def _anthropic_chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args, **kwargs) -> LLMResponse:
        """
        Make a chat completion request to Anthropic API.
        """
        try:
            logger.info("Making Anthropic API request")
            
            # Filter out unsupported parameters for Anthropic API
            # Supported parameters: max_tokens, temperature, top_p, top_k, stop_sequences, stream
            supported_params = {
                'max_tokens', 'temperature', 'top_p', 'top_k', 'stop_sequences', 'stream'
            }
            
            # Filter kwargs to only include supported parameters
            filtered_kwargs = {k: v for k, v in kwargs.items() if k in supported_params}
            
            # Ensure max_tokens is set if not provided
            if 'max_tokens' not in filtered_kwargs:
                filtered_kwargs['max_tokens'] = 4096  # Set a reasonable default
            
            # Convert OpenAI-style messages to Anthropic format
            # Anthropic expects: system (top-level), messages (user/assistant only)
            anthropic_messages = []
            system_content = None
            
            for message in messages:
                if message['role'] == 'system':
                    system_content = message['content']
                elif message['role'] in ['user', 'assistant']:
                    anthropic_messages.append(message)
                else:
                    # Skip unsupported roles
                    continue
            
            # Prepare the API call parameters
            api_params = {
                'model': self.model.value,
                'messages': anthropic_messages,
                **filtered_kwargs
            }
            
            # Add system parameter if present
            if system_content:
                api_params['system'] = system_content
                
            response = await self.anthropic_client.messages.create(**api_params, stream=False)
            
            # Extract the text content and clean it up
            content = response.content[0].text
            
            # Remove markdown code block formatting if present
            if content.startswith('```json\n') and content.endswith('\n```'):
                content = content[8:-4]  # Remove ```json\n and \n```
            elif content.startswith('```') and content.endswith('```'):
                content = content[3:-3]  # Remove ``` and ```
            
            return LLMResponse(content=content)
            
        except Exception as e:
            logger.error(f"Error in Anthropic API call: {str(e)}")
            raise e

