import typing as t

from shared.constants.llm import GeminiModel, OpenAIModel, AnthropicModel


LLMModelType = t.Union[OpenAIModel, GeminiModel, AnthropicModel]
