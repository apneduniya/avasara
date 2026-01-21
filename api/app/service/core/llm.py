import typing as t
import asyncio
from datetime import timedelta
from openai import AsyncOpenAI, RateLimitError
from openai.types.chat import ChatCompletion
import google.generativeai as genai
from google.generativeai import types as genai_types
from anthropic import AsyncAnthropic

from app.core.logging import logger
from shared.constants.timestamp import UTCDateTime, utc_now
from infra.config import config
from app.type_defs.llm import LLMModelType

from shared.constants.llm import OpenAIModel, GeminiModel, AnthropicModel
from shared.schemas.llm import LLMResponse


class RateLimitTracker:
    """
    Global rate limit tracker to coordinate all LLM requests.
    Prevents multiple requests from hitting rate limits simultaneously.
    """
    def __init__(self):
        self._cooldown_until: t.Optional[UTCDateTime] = None
        self._lock = asyncio.Lock()
        self._model_cooldowns: t.Dict[str, UTCDateTime] = {}
    
    async def wait_if_needed(self, model: str) -> None:
        """
        Wait if we're in a global cooldown period for this model.
        
        Args:
            model: The model name to check cooldown for
        """
        async with self._lock:
            cooldown_until = self._model_cooldowns.get(model)
            if cooldown_until:
                wait_time = (cooldown_until - utc_now()).total_seconds()
                if wait_time > 0:
                    self._waiting_count += 1
                    waiting_count = self._waiting_count
                    cooldown_time = cooldown_until.strftime('%H:%M:%S')
                    logger.info(
                        f"⏱️  Global rate limit active | Model: {model} | "
                        f"Waiting: {wait_time:.1f}s | Cooldown until: {cooldown_time} | "
                        f"Coordinated requests waiting: {waiting_count} | "
                        f"Reason: Another job hit rate limit, coordinating retry across all hubs"
                    )
                    # Release lock during sleep to allow other operations
                    self._lock.release()
                    try:
                        await asyncio.sleep(wait_time)
                    finally:
                        await self._lock.acquire()
                        self._waiting_count -= 1
                    logger.debug(
                        f"✅ Cooldown expired for {model} | Ready to make API call"
                    )
                else:
                    # Cooldown expired, clear it
                    del self._model_cooldowns[model]
                    self._waiting_count = 0
                    logger.debug(f"🧹 Auto-cleared expired cooldown for {model}")
    
    async def set_cooldown(self, model: str, seconds: float) -> None:
        """
        Set a cooldown period after hitting rate limit.
        Only extends cooldown if new time is later than existing.
        
        Args:
            model: The model name to set cooldown for
            seconds: Number of seconds to wait
        """
        async with self._lock:
            cooldown_until = utc_now() + timedelta(seconds=seconds)
            existing = self._model_cooldowns.get(model)
            
            if not existing or cooldown_until > existing:
                self._model_cooldowns[model] = cooldown_until
                action = "Extended" if existing else "Set"
                logger.warning(
                    f"🚫 {action} global rate limit cooldown | Model: {model} | "
                    f"Duration: {seconds:.1f}s | Until: {cooldown_until.strftime('%H:%M:%S')} | "
                    f"Impact: All concurrent requests will wait before retry"
                )
            else:
                logger.debug(
                    f"⏭️  Cooldown already active for {model} with longer duration, skipping"
                )
    
    async def clear_cooldown(self, model: str) -> None:
        """Clear cooldown for a specific model."""
        async with self._lock:
            if model in self._model_cooldowns:
                del self._model_cooldowns[model]
                logger.info(
                    f"✅ Rate limit recovered | Model: {model} | "
                    f"Status: Cooldown cleared | All requests can proceed normally"
                )


class LLM(t.Generic[LLMModelType]):
    """
    A generic LLM client that supports different LLM models.
    
    This class provides a unified interface for interacting with different LLM models.
    It uses type hints to ensure type safety when working with different model types.
    
    Rate Limit Coordination:
    - Uses a CLASS-LEVEL rate limit tracker shared across ALL LLM instances
    - This means ALL resource hubs (Karma, Superteam, Luma) coordinate together
    - When one hub hits a rate limit, all other hubs wait automatically
    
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
    
    # CLASS-LEVEL rate limit tracker - shared across ALL LLM instances and ALL resource hubs
    _shared_rate_limit_tracker: t.ClassVar[t.Optional[RateLimitTracker]] = None
    
    def __init__(self, model: LLMModelType):
        self.model = model

        self.openai_client: t.Optional[AsyncOpenAI] = None
        self.gemini_client: t.Any = None  # google.generativeai.Client typing incomplete
        self.anthropic_client: t.Optional[AsyncAnthropic] = None

        # Initialize the shared rate limit tracker (only once, on first instance)
        if LLM._shared_rate_limit_tracker is None:
            LLM._shared_rate_limit_tracker = RateLimitTracker()
            logger.info(
                "🔒 Global Rate Limit Tracker Initialized | "
                "Scope: Shared across ALL resource hubs (Karma, Superteam, Luma, etc.)"
            )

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
                self.gemini_client = genai.Client()  # pyright: ignore[reportAttributeAccessIssue]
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

    async def _openai_chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args: t.Any, **kwargs: t.Any) -> LLMResponse:
        """
        Make a chat completion request to OpenAI API with global rate limit coordination.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content' keys
            *args: Additional positional arguments
            **kwargs: Additional keyword arguments for the API call
            
        Returns:
            LLMResponse: Dictionary containing the API response with at least a 'content' key
        """
        max_retries = config.LLM_MAX_RETRIES
        base_delay = config.LLM_BASE_RETRY_DELAY
        model_name = self.model.value
        assert self._shared_rate_limit_tracker is not None
        
        for attempt in range(max_retries):
            try:
                # ✅ GLOBAL COOLDOWN CHECK - Wait if another hub/job hit rate limit
                await self._shared_rate_limit_tracker.wait_if_needed(model_name)
                
                logger.info(
                    f"🤖 LLM API Request | Provider: OpenAI | Model: {model_name} | "
                    f"Attempt: {attempt + 1}/{max_retries} | Messages: {len(messages)}"
                )
                
                assert self.openai_client is not None
                start_time = utc_now()
                response: ChatCompletion = await self.openai_client.chat.completions.create(
                    model=model_name,
                    messages=t.cast(t.Any, messages),
                    *args,
                    **kwargs
                )
                duration = (utc_now() - start_time).total_seconds()
                
                # Success! Clear any existing cooldown
                await self._shared_rate_limit_tracker.clear_cooldown(model_name)
                
                tokens_used = getattr(response.usage, 'total_tokens', 'N/A')
                logger.info(
                    f"✅ LLM API Success | Model: {model_name} | "
                    f"Duration: {duration:.2f}s | Tokens: {tokens_used} | "
                    f"Attempt: {attempt + 1}/{max_retries}"
                )
                
                content = response.choices[0].message.content or ""
                return LLMResponse(content=content)
                
            except RateLimitError as e:
                if attempt < max_retries - 1:
                    # Calculate exponential backoff
                    calculated_delay = base_delay * (2 ** attempt)
                    
                    # Try to extract wait time from error message if available
                    error_str = str(e)
                    suggested_delay = None
                    if "Please try again in" in error_str:
                        try:
                            import re
                            match = re.search(r'try again in (\d+\.?\d*)s', error_str)
                            if match:
                                suggested_delay = float(match.group(1))
                                delay = max(calculated_delay, suggested_delay + 1)  # Add 1 second buffer
                            else:
                                delay = calculated_delay
                        except Exception:
                            delay = calculated_delay
                    else:
                        delay = calculated_delay
                    
                    # Extract rate limit details from error if available
                    limit_info = "N/A"
                    if "Limit" in error_str and "Used" in error_str:
                        try:
                            import re
                            limit_match = re.search(r'Limit (\d+), Used (\d+), Requested (\d+)', error_str)
                            if limit_match:
                                limit_info = f"Limit: {limit_match.group(1)}, Used: {limit_match.group(2)}, Requested: {limit_match.group(3)}"
                        except Exception:
                            pass
                    
                    # ✅ SET GLOBAL COOLDOWN - All other hubs/jobs will wait
                    await self._shared_rate_limit_tracker.set_cooldown(model_name, delay)
                    
                    delay_source = f"API suggested: {suggested_delay:.1f}s" if suggested_delay else f"Exponential backoff: {calculated_delay:.1f}s"
                    logger.warning(
                        f"⚠️  Rate Limit Hit | Model: {model_name} | "
                        f"Attempt: {attempt + 1}/{max_retries} | Retry in: {delay:.1f}s | "
                        f"Delay source: {delay_source} | Rate limit: {limit_info}"
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(
                        f"❌ Rate Limit Exhausted | Model: {model_name} | "
                        f"Failed after {max_retries} attempts | Error: {str(e)[:200]} | "
                        f"Action needed: Increase LLM_MAX_RETRIES or reduce LLM_MAX_CONCURRENT_REQUESTS"
                    )
                    raise e
                    
            except Exception as e:
                error_type = type(e).__name__
                logger.error(
                    f"❌ OpenAI API Error | Model: {model_name} | "
                    f"Attempt: {attempt + 1}/{max_retries} | Error type: {error_type} | "
                    f"Details: {str(e)[:300]}"
                )
                raise e
        
        # Should never reach here, but satisfy pyright
        raise RuntimeError(f"Exhausted all {max_retries} retries without success")
        
    async def _gemini_chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args: t.Any, **kwargs: t.Any) -> LLMResponse:
        """
        Make a chat completion request to Gemini API with global rate limit coordination.
        """
        model_name = self.model.value
        assert self._shared_rate_limit_tracker is not None
        
        try:
            # Check global cooldown before making request
            await self._shared_rate_limit_tracker.wait_if_needed(model_name)
            
            # Convert messages to Gemini format
            user_message = messages[-1]["content"]
            gemini_messages = [genai_types.Content(parts=[genai_types.Part(text=message["content"])]) for message in messages[:-1]]  # pyright: ignore[reportAttributeAccessIssue]

            logger.info("Making Gemini API request")
            assert self.gemini_client is not None
            chat = self.gemini_client.aio.chats.create(
                model=model_name,
                history=t.cast(t.Any, gemini_messages),
                *args,
                **kwargs
            )

            response = await chat.send_message(user_message)
            
            # Success! Clear any existing cooldown
            await self._shared_rate_limit_tracker.clear_cooldown(model_name)
            return LLMResponse(content=response.text or "")
            
        except Exception as e:
            # If it's a rate limit error, set cooldown
            if "rate" in str(e).lower() or "quota" in str(e).lower():
                await self._shared_rate_limit_tracker.set_cooldown(model_name, 60)  # Default 60s cooldown
            logger.error(f"Error in Gemini API call: {str(e)}")
            raise e
        
    async def _anthropic_chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args: t.Any, **kwargs: t.Any) -> LLMResponse:
        """
        Make a chat completion request to Anthropic API with global rate limit coordination.
        """
        model_name = self.model.value
        assert self._shared_rate_limit_tracker is not None
        
        try:
            # Check global cooldown before making request
            await self._shared_rate_limit_tracker.wait_if_needed(model_name)
            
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
            
            assert self.anthropic_client is not None
            response = await self.anthropic_client.messages.create(**api_params, stream=False)
            
            # Extract the text content and clean it up
            first_block = response.content[0]
            content = getattr(first_block, 'text', None) or str(first_block)
            
            # Remove markdown code block formatting if present
            if content.startswith('```json\n') and content.endswith('\n```'):
                content = content[8:-4]  # Remove ```json\n and \n```
            elif content.startswith('```') and content.endswith('```'):
                content = content[3:-3]  # Remove ``` and ```
            
            # Success! Clear any existing cooldown
            await self._shared_rate_limit_tracker.clear_cooldown(model_name)
            return LLMResponse(content=content)
            
        except Exception as e:
            # If it's a rate limit error, set cooldown
            if "rate" in str(e).lower() or "429" in str(e):
                await self._shared_rate_limit_tracker.set_cooldown(model_name, 60)  # Default 60s cooldown
            logger.error(f"Error in Anthropic API call: {str(e)}")
            raise e

