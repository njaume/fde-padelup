"""LLMRepository implementation using the Anthropic API."""

import anthropic

from src.domain.errors import LLMError
from src.domain.llm_response import LLMResponse


class AnthropicLLMRepository:
    def __init__(self, api_key: str, model: str, max_tokens: int = 600, timeout: float = 30.0):
        # max_retries=0: API errors reach the service as they are, and the service logs them.
        self._client = anthropic.Anthropic(api_key=api_key, timeout=timeout, max_retries=0)
        self._model = model
        self._max_tokens = max_tokens

    def generate(self, system: str, messages: list[dict]) -> LLMResponse:
        try:
            resp = self._client.messages.create(
                model=self._model,
                max_tokens=self._max_tokens,
                system=system,
                messages=messages,
            )
        except anthropic.AuthenticationError as e:
            raise LLMError("authentication", "invalid API key or missing permissions") from e
        except anthropic.RateLimitError as e:
            raise LLMError("rate_limit", "API usage limit exceeded") from e
        except anthropic.APITimeoutError as e:
            raise LLMError("timeout", "the API did not answer in time") from e
        except anthropic.APIConnectionError as e:
            raise LLMError("connection", "could not connect to the API") from e
        except anthropic.APIStatusError as e:
            raise LLMError(f"api_{e.status_code}", str(e.message)) from e

        text = "".join(b.text for b in resp.content if b.type == "text")
        return LLMResponse(
            text=text,
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
        )
