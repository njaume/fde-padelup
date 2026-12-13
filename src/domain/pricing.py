"""Cost in USD computed from the tokens reported by the API (the `usage` field)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Pricing:
    """USD per million tokens, from the model's published prices."""

    input_usd_per_mtok: float
    output_usd_per_mtok: float

    def cost_usd(self, input_tokens: int, output_tokens: int) -> float:
        return (
            input_tokens / 1_000_000 * self.input_usd_per_mtok
            + output_tokens / 1_000_000 * self.output_usd_per_mtok
        )
