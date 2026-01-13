import typing as t

from shared.constants.llm import GeminiModel, OpenAIModel, AnthropicModel


LLMModelType = t.TypeVar("LLMModelType", bound=t.Union[OpenAIModel, GeminiModel, AnthropicModel])

# Type alias for using as annotation (TypeVars are for generics only)
LLMModel = t.Union[OpenAIModel, GeminiModel, AnthropicModel]

