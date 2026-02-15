from pydantic import BaseModel


class LLMResponse(BaseModel):
    content: str
    tokens_used: int | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
