

from app.types.llm import LLMModelType
from app.static.llm import AnthropicModel


# Default LLM Model
DEFAULT_LLM_MODEL: LLMModelType = AnthropicModel.CLAUDE_3_5_SONNET


# Default Embedding Configuration
DEFAULT_EMBEDDING_MODEL: str = "text-embedding-3-small"
DEFAULT_EMBEDDING_CHUNK_SIZE: int = 300
DEFAULT_EMBEDDING_TOP_K: int = 5

# Log colors
LOG_COLORS = {
    "DEBUG": "cyan",
    "INFO": "green",
    "WARNING": "yellow",
    "ERROR": "red",
    "CRITICAL": "red,bg_white",
}
