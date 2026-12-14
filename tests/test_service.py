import json

import pytest

from src.domain.errors import LLMError
from src.domain.models import Input
from src.domain.pricing import Pricing
from src.motor import load_prompt_builder
from src.repositories.mock_ranking_repository import MockRankingRepository
from src.services.registration_service import RegistrationService
from tests.conftest import INPUT, OUTPUT_OK, FakeLLMRepository, resp


def service(llm):
    return RegistrationService(MockRankingRepository(), llm, load_prompt_builder(), Pricing(0.10, 0.50))


def register_team(llm):
    return service(llm).register_tournament_team(Input.model_validate(INPUT))


def test_success_first_attempt_and_cost():
    r = register_team(FakeLLMRepository(resp(OUTPUT_OK)))
    assert r.ok and r.attempts == 1
    assert r.output.status.value == "confirmed"
    assert r.metering.cost_usd == pytest.approx(1000 / 1e6 * 0.10 + 100 / 1e6 * 0.50)


def test_tolerates_json_inside_code_fence():
    r = register_team(FakeLLMRepository(resp("```json\n" + json.dumps(OUTPUT_OK) + "\n```")))
    assert r.ok


def test_retries_once_and_recovers():
    llm = FakeLLMRepository(resp({**OUTPUT_OK, "confidence": 7}), resp(OUTPUT_OK))
    r = register_team(llm)
    assert r.ok and r.attempts == 2
    assert r.metering.input_tokens == 2000  # sum of both attempts
    assert "confidence" in llm.calls[1][-1]["content"]  # the retry tells the model the field


def test_structured_error_if_it_fails_twice():
    llm = FakeLLMRepository(resp({**OUTPUT_OK, "status": "maybe"}), resp("not json"))
    r = register_team(llm)
    assert not r.ok and r.attempts == 2
    assert r.error["type"] == "invalid_output"
    assert r.error["failed_fields"][0]["field"] == "(json)"
    assert len(llm.calls) == 2  # a single retry


def test_api_error_is_returned_not_raised():
    r = register_team(FakeLLMRepository(LLMError("rate_limit", "limit exceeded")))
    assert not r.ok
    assert r.error == {"type": "api_error", "subtype": "rate_limit", "detail": "limit exceeded"}


def test_prompt_includes_ranking_and_message():
    llm = FakeLLMRepository(resp(OUTPUT_OK))
    register_team(llm)
    content = llm.calls[0][0]["content"]
    assert "J-002 | Martín Acosta | 6ta" in content and "me anoto con Martín Acosta" in content
