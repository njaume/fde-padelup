"""Result of registering a message: what the service hands back to the controller."""

from dataclasses import dataclass

from src.domain.models import Output


@dataclass(frozen=True)
class Metering:
    input_tokens: int
    output_tokens: int
    cost_usd: float
    latency_ms: float


@dataclass(frozen=True)
class RegistrationResult:
    metering: Metering
    attempts: int
    output: Output | None = None
    error: dict | None = None

    @property
    def ok(self) -> bool:
        return self.output is not None
