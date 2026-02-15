import typing as t
import asyncio
from datetime import timedelta

from shared.constants.timestamp import UTCDateTime, utc_now
from openai import AsyncOpenAI, RateLimitError
from openai.types.chat import ChatCompletion
from google import genai
from google.genai import types as genai_types
from anthropic import AsyncAnthropic

from app.core.logging import logger
from infra.config import config
from app.type_defs.llm import LLMModelType
from shared.constants.llm import OpenAIModel, GeminiModel, AnthropicModel
from app.schemas.llm import LLMResponse


class RateLimitTracker:
    """
    Global rate limit tracker to coordinate all LLM requests.
    Prevents multiple requests from hitting rate limits simultaneously.
    """
    def __init__(self):
        self._cooldown_until: t.Optional[UTCDateTime] = None
        self._lock = asyncio.Lock()
        self._model_cooldowns: t.Dict[str, UTCDateTime] = {}
        self._waiting_count = 0
    
    async def wait_if_needed(self, model: str) -> None:
        """Wait if we're in a global cooldown period for this model."""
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
                        f"Coordinated requests waiting: {waiting_count}"
                    )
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
                    del self._model_cooldowns[model]
                    self._waiting_count = 0
                    logger.debug(f"🧹 Auto-cleared expired cooldown for {model}")
    
    async def set_cooldown(self, model: str, seconds: float) -> None:
        """Set a cooldown period after hitting rate limit."""
        async with self._lock:
            cooldown_until = utc_now() + timedelta(seconds=seconds)
            existing = self._model_cooldowns.get(model)
            
            if not existing or cooldown_until > existing:
                self._model_cooldowns[model] = cooldown_until
                action = "Extended" if existing else "Set"
                logger.warning(
                    f"🚫 {action} global rate limit cooldown | Model: {model} | "
                    f"Duration: {seconds:.1f}s | Until: {cooldown_until.strftime('%H:%M:%S')}"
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
                    f"Status: Cooldown cleared"
                )


class LLM:
    """
    A generic LLM client that supports different LLM models.
    Uses a CLASS-LEVEL rate limit tracker shared across ALL LLM instances.
    """
    
    _shared_rate_limit_tracker: t.ClassVar[t.Optional["RateLimitTracker"]] = None
    
    def __init__(self, model: LLMModelType):
        self.model = model

        self.openai_client: t.Optional[AsyncOpenAI] = None
        self.gemini_client: t.Optional[genai.Client] = None
        self.anthropic_client: t.Optional[AsyncAnthropic] = None

        if LLM._shared_rate_limit_tracker is None:
            LLM._shared_rate_limit_tracker = RateLimitTracker()
            logger.info(
                "🔒 Global Rate Limit Tracker Initialized | "
                "Scope: Shared across ALL resource hubs"
            )

        self._validate_model()
        self.model._validate_env_var()

    def _validate_model(self) -> None:
        """Validate the model type and initialize the clients."""
        match self.model:
            case OpenAIModel.GPT_4O | OpenAIModel.GPT_4O_MINI:
                # Explicitly pass API key from config
                self.openai_client = AsyncOpenAI(api_key=config.OPENAI_API_KEY)
            case GeminiModel.GEMINI_1_5_PRO | GeminiModel.GEMINI_1_5_FLASH | GeminiModel.GEMINI_2_0_FLASH:
                self.gemini_client = genai.Client(api_key=config.GOOGLE_API_KEY)
            case AnthropicModel.CLAUDE_3_5_SONNET | AnthropicModel.CLAUDE_3_7_SONNET:
                self.anthropic_client = AsyncAnthropic(api_key=config.ANTHROPIC_API_KEY)
            case _:
                logger.debug(f"Unsupported model: {self.model}")
                raise ValueError(f"Unsupported model: {self.model}")

    async def chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args, **kwargs) -> LLMResponse:
        """Make a chat completion request to the appropriate LLM API."""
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
        """Make a chat completion request to OpenAI API with rate limit coordination."""
        max_retries = config.LLM_MAX_RETRIES
        base_delay = config.LLM_BASE_RETRY_DELAY
        model_name = self.model.value
        assert self._shared_rate_limit_tracker is not None
        
        for attempt in range(max_retries):
            try:
                await self._shared_rate_limit_tracker.wait_if_needed(model_name)
                
                logger.info(
                    f"🤖 LLM API Request | Provider: OpenAI | Model: {model_name} | "
                    f"Attempt: {attempt + 1}/{max_retries} | Messages: {len(messages)}"
                )
                
                start_time = utc_now()
                assert self.openai_client is not None
                response: ChatCompletion = await self.openai_client.chat.completions.create(
                    model=model_name,
                    messages=t.cast(t.Any, messages),
                    *args,
                    **kwargs
                )
                duration = (utc_now() - start_time).total_seconds()
                
                await self._shared_rate_limit_tracker.clear_cooldown(model_name)
                
                tokens_used = getattr(response.usage, 'total_tokens', None)
                input_tokens = getattr(response.usage, 'prompt_tokens', None)
                output_tokens = getattr(response.usage, 'completion_tokens', None)
                
                logger.info(
                    f"✅ LLM API Success | Model: {model_name} | "
                    f"Duration: {duration:.2f}s | Tokens: {tokens_used or 'N/A'} "
                    f"(In: {input_tokens or 'N/A'}, Out: {output_tokens or 'N/A'})"
                )
                
                content = response.choices[0].message.content
                return LLMResponse(
                    content=content or "", 
                    tokens_used=tokens_used,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens
                )
                
            except RateLimitError as e:
                if attempt < max_retries - 1:
                    calculated_delay = base_delay * (2 ** attempt)
                    
                    error_str = str(e)
                    suggested_delay = None
                    if "Please try again in" in error_str:
                        try:
                            import re
                            match = re.search(r'try again in (\d+\.?\d*)s', error_str)
                            if match:
                                suggested_delay = float(match.group(1))
                                delay = max(calculated_delay, suggested_delay + 1)
                            else:
                                delay = calculated_delay
                        except Exception:
                            delay = calculated_delay
                    else:
                        delay = calculated_delay
                    
                    await self._shared_rate_limit_tracker.set_cooldown(model_name, delay)
                    
                    logger.warning(
                        f"⚠️  Rate Limit Hit | Model: {model_name} | "
                        f"Attempt: {attempt + 1}/{max_retries} | Retry in: {delay:.1f}s"
                    )
                    await asyncio.sleep(delay)
                else:
                    logger.error(
                        f"❌ Rate Limit Exhausted | Model: {model_name} | "
                        f"Failed after {max_retries} attempts"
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
        
        # This should never be reached as the loop always returns or raises
        raise RuntimeError(f"Unexpected exit from retry loop for model {model_name}")
        
    async def _gemini_chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args, **kwargs) -> LLMResponse:
        """Make a chat completion request to Gemini API."""
        model_name = self.model.value
        assert self._shared_rate_limit_tracker is not None
        
        try:
            await self._shared_rate_limit_tracker.wait_if_needed(model_name)
            
            user_message = messages[-1]["content"]
            gemini_messages = [genai_types.Content(parts=[genai_types.Part(text=message["content"])]) for message in messages[:-1]]

            logger.info("Making Gemini API request")
            assert self.gemini_client is not None
            chat = self.gemini_client.aio.chats.create(
                model=model_name,
                history=t.cast(t.Any, gemini_messages),
                *args,
                **kwargs
            )

            response = await chat.send_message(user_message)
            
            await self._shared_rate_limit_tracker.clear_cooldown(model_name)
            
            # Extract token usage if available
            input_tokens = getattr(response.usage_metadata, 'prompt_token_count', None)
            output_tokens = getattr(response.usage_metadata, 'candidates_token_count', None)
            tokens_used = (input_tokens + output_tokens) if input_tokens is not None and output_tokens is not None else None

            logger.info(
                f"✅ LLM API Success | Model: {model_name} | Tokens: {tokens_used or 'N/A'} "
                f"(In: {input_tokens or 'N/A'}, Out: {output_tokens or 'N/A'})"
            )

            return LLMResponse(
                content=response.text or "",
                tokens_used=tokens_used,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )
            
        except Exception as e:
            if "rate" in str(e).lower() or "quota" in str(e).lower():
                await self._shared_rate_limit_tracker.set_cooldown(model_name, 60)
            logger.error(f"Error in Gemini API call: {str(e)}")
            raise e
        
    async def _anthropic_chat_completion(self, messages: t.List[t.Dict[str, t.Any]], *args, **kwargs) -> LLMResponse:
        """Make a chat completion request to Anthropic API."""
        model_name = self.model.value
        assert self._shared_rate_limit_tracker is not None
        
        try:
            await self._shared_rate_limit_tracker.wait_if_needed(model_name)
            
            logger.info("Making Anthropic API request")
            
            supported_params = {
                'max_tokens', 'temperature', 'top_p', 'top_k', 'stop_sequences', 'stream'
            }
            
            filtered_kwargs = {k: v for k, v in kwargs.items() if k in supported_params}
            
            if 'max_tokens' not in filtered_kwargs:
                filtered_kwargs['max_tokens'] = 4096
            
            anthropic_messages = []
            system_content = None
            
            for message in messages:
                if message['role'] == 'system':
                    system_content = message['content']
                elif message['role'] in ['user', 'assistant']:
                    anthropic_messages.append(message)
                else:
                    continue
            
            api_params: t.Dict[str, t.Any] = {
                'model': self.model.value,
                'messages': anthropic_messages,
                **filtered_kwargs
            }
            
            if system_content:
                api_params['system'] = system_content
            
            assert self.anthropic_client is not None
            response = await self.anthropic_client.messages.create(**api_params, stream=False)
            
            first_block = response.content[0]
            content = getattr(first_block, 'text', None) or str(first_block)
            
            if content.startswith('```json\n') and content.endswith('\n```'):
                content = content[8:-4]
            elif content.startswith('```') and content.endswith('```'):
                content = content[3:-3]
            
            await self._shared_rate_limit_tracker.clear_cooldown(model_name)
            
            # Extract token usage if available
            input_tokens = getattr(response.usage, 'input_tokens', None)
            output_tokens = getattr(response.usage, 'output_tokens', None)
            tokens_used = (input_tokens + output_tokens) if input_tokens is not None and output_tokens is not None else None

            logger.info(
                f"✅ LLM API Success | Model: {model_name} | Tokens: {tokens_used or 'N/A'} "
                f"(In: {input_tokens or 'N/A'}, Out: {output_tokens or 'N/A'})"
            )

            return LLMResponse(
                content=content,
                tokens_used=tokens_used,
                input_tokens=input_tokens,
                output_tokens=output_tokens
            )
            
        except Exception as e:
            if "rate" in str(e).lower() or "429" in str(e):
                await self._shared_rate_limit_tracker.set_cooldown(model_name, 60)
            logger.error(f"Error in Anthropic API call: {str(e)}")
            raise e
