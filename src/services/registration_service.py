"""Registration service: the business process.

Flow: ask the ranking -> build the prompt (domain PromptBuilder) -> ask the model -> validate the answer against
Output -> (if it fails) log the field, retry once -> (if it fails again) return a
structured error. API errors are also returned as a result, never raised.
"""

import json
import logging
import time

from pydantic import ValidationError

from src.domain.errors import LLMError
from src.domain.models import Input, Output
from src.domain.pricing import Pricing
from src.domain.prompt_builder import PromptBuilder
from src.domain.result import Metering, RegistrationResult
from src.repositories.llm_repository import LLMRepository
from src.repositories.ranking_repository import RankingRepository

log = logging.getLogger("service")

MAX_ATTEMPTS = 2  # first call + one retry


def _validation_errors(e: ValidationError) -> list[dict]:
    """List of {field, reason}: which field failed and why."""
    return [
        {"field": ".".join(str(p) for p in err["loc"]) or "(cross-field rule)",
         "reason": err["msg"]}
        for err in e.errors()
    ]


def _extract_json(text: str) -> dict:
    """Tolerates the model wrapping the JSON in ```json ... ``` fences."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise json.JSONDecodeError("no JSON object in the response", text, 0)
    return json.loads(text[start : end + 1])


class RegistrationService:
    def __init__(self, ranking_repository: RankingRepository, llm_repository: LLMRepository,
                 prompt_builder: PromptBuilder, pricing: Pricing):
        self._ranking = ranking_repository
        self._llm = llm_repository
        self._prompts = prompt_builder
        self._pricing = pricing

    def register_tournament_team(self, entry: Input) -> RegistrationResult:
        system = self._prompts.build_system()
        messages = [{"role": "user",
                     "content": self._prompts.build_user(entry, self._ranking.list_players())}]

        input_tokens = output_tokens = 0
        latency_ms = 0.0
        failed: list[dict] = []

        for attempt in range(1, MAX_ATTEMPTS + 1):
            started = time.perf_counter()
            try:
                response = self._llm.generate(system, messages)
            except LLMError as e:
                latency_ms += (time.perf_counter() - started) * 1000
                log.error("API error (attempt %d): %s", attempt, e)
                return RegistrationResult(
                    error={"type": "api_error", "subtype": e.kind, "detail": e.detail},
                    attempts=attempt,
                    metering=self._metering(input_tokens, output_tokens, latency_ms),
                )
            latency_ms += (time.perf_counter() - started) * 1000
            input_tokens += response.input_tokens
            output_tokens += response.output_tokens

            try:
                output = Output.model_validate(_extract_json(response.text))
            except json.JSONDecodeError:
                failed = [{"field": "(json)", "reason": "the response is not valid JSON"}]
            except ValidationError as e:
                failed = _validation_errors(e)
            else:
                return RegistrationResult(
                    output=output,
                    attempts=attempt,
                    metering=self._metering(input_tokens, output_tokens, latency_ms),
                )

            log.warning("invalid output (attempt %d), failed fields: %s",
                        attempt, [f["field"] for f in failed])
            if attempt < MAX_ATTEMPTS:
                detail = "; ".join(f"{f['field']}: {f['reason']}" for f in failed)
                messages += [
                    {"role": "assistant", "content": response.text},
                    {"role": "user", "content": (
                        f"Your answer did not meet the contract. Errors: {detail}. "
                        "Answer again with ONLY the corrected JSON."
                    )},
                ]

        return RegistrationResult(
            error={"type": "invalid_output", "failed_fields": failed,
                   "detail": f"the output did not validate after {MAX_ATTEMPTS} attempts"},
            attempts=MAX_ATTEMPTS,
            metering=self._metering(input_tokens, output_tokens, latency_ms),
        )

    def _metering(self, input_tokens: int, output_tokens: int, latency_ms: float) -> Metering:
        return Metering(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cost_usd=self._pricing.cost_usd(input_tokens, output_tokens),
            latency_ms=round(latency_ms, 1),
        )
