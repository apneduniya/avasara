import typing as t

from static.llm import GeminiModel, OpenAIModel, AnthropicModel


LLMModelType = t.TypeVar("LLMModelType", bound=t.Union[OpenAIModel, GeminiModel, AnthropicModel])


