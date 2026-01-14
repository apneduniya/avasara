from shared.utils.llm_base import LLMModelEnum

class OpenAIModel(LLMModelEnum):
    GPT_4O = "gpt-4o"
    GPT_4O_MINI = "gpt-4o-mini"

    @property
    def env_var(self) -> str:
        return "OPENAI_API_KEY"

class GeminiModel(LLMModelEnum):
    GEMINI_1_5_PRO = "gemini-1.5-pro"
    GEMINI_1_5_FLASH = "gemini-1.5-flash"
    GEMINI_2_0_FLASH = "gemini-2.0-flash"

    @property
    def env_var(self) -> str:
        return "GOOGLE_API_KEY"

class AnthropicModel(LLMModelEnum):
    CLAUDE_3_5_SONNET = "claude-3-5-sonnet-20241022"
    CLAUDE_3_7_SONNET = "claude-3-haiku-20240307"

    @property
    def env_var(self) -> str:
        return "ANTHROPIC_API_KEY"

# Default LLM Model
DEFAULT_LLM_MODEL = OpenAIModel.GPT_4O

# Default Embedding Configuration
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"
DEFAULT_EMBEDDING_CHUNK_SIZE = 300
DEFAULT_EMBEDDING_TOP_K = 5
