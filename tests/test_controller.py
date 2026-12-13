from src.domain.errors import LLMError
from src.domain.pricing import Pricing
from src.motor import build_controller
from tests.conftest import INPUT, OUTPUT_OK, FakeLLMRepository, resp


def controller(llm):
    return build_controller(llm, Pricing(0.10, 0.50))


def test_valid_payload_returns_ok_response_with_metering():
    r = controller(FakeLLMRepository(resp(OUTPUT_OK))).handle(INPUT)
    assert r["ok"] is True
    assert r["output"]["status"] == "confirmed"
    assert set(r["metering"]) == {"input_tokens", "output_tokens", "cost_usd", "latency_ms"}


def test_invalid_payload_does_not_call_the_model():
    llm = FakeLLMRepository()
    r = controller(llm).handle({**INPUT, "player_id": "x"})
    assert r["ok"] is False and r["error"]["type"] == "invalid_input"
    assert r["error"]["failed_fields"][0]["field"] == "player_id"
    assert llm.calls == []


def test_service_errors_are_passed_through_in_the_response():
    r = controller(FakeLLMRepository(LLMError("rate_limit", "limit exceeded"))).handle(INPUT)
    assert r["ok"] is False
    assert r["error"]["type"] == "api_error" and r["attempts"] == 1
