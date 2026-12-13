from dataclasses import dataclass


@dataclass(frozen=True)
class LLMResponse:
    """What a model call returns: the text and the tokens reported by the API."""

    text: str
    input_tokens: int
    output_tokens: int
