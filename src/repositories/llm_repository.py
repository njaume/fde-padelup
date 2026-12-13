"""Repository interface for the language model.

The service does not know whether Anthropic or OpenAI is behind it: it only asks for a
text generation and gets back the text plus the tokens used.
"""

from typing import Protocol

from src.domain.llm_response import LLMResponse


class LLMRepository(Protocol):
    def generate(self, system: str, messages: list[dict]) -> LLMResponse:
        """Raises LLMError (domain) if the API fails."""
        ...
