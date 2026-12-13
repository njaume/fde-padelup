"""Shows the error handling. Usage:  python -m scripts.demo_errors

Case A (no API): a test client returns an invalid output twice
        -> you see which field failed, the retry and the structured error.
Case B (real API): an invalid key is used on purpose
        -> you see the API error captured and returned as a structured error.
Case C: invalid input (malformed player id) -> rejected before calling the model.
"""

import json
import logging

from src.config import load_config
from src.domain.pricing import Pricing
from src.domain.llm_response import LLMResponse
from src.motor import build_controller
from src.repositories.anthropic_llm_repository import AnthropicLLMRepository

INPUT = {
    "message": "Hola! Soy Lucas Ferreyra, me anoto con Martín Acosta. Jugamos después de las 18.",
    "role": "player", "player_id": "J-001", "tournament_id": "T-014", "tournament_category": "6ta",
}


class InvalidOutputLLMRepository:
    """Simulates a model that breaks the contract: unknown status and confidence out of range."""

    def generate(self, system, messages):
        text = json.dumps({
            "status": "maybe", "detected_players": ["Lucas Ferreyra", "Martín Acosta"],
            "missing_fields": [], "player_reply": "Quedaron anotados!",
            "requires_human": False, "confidence": 7, "reason": "both appear in the ranking",
        })
        return LLMResponse(text=text, input_tokens=900, output_tokens=80)


def default_model() -> str:
    """Case B does not need a real key; without a .env it uses the default model."""
    try:
        return load_config().model
    except Exception:
        return "claude-haiku-5-5"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    pricing = Pricing(0.10, 0.50)

    print("=== Case A: invalid model output (test client) ===")
    controller = build_controller(InvalidOutputLLMRepository(), pricing)
    print(json.dumps(controller.handle(INPUT), ensure_ascii=False, indent=2))

    print("\n=== Case B: real API error (invalid key) ===")
    controller = build_controller(AnthropicLLMRepository("invalid-key", default_model()), pricing)
    print(json.dumps(controller.handle(INPUT), ensure_ascii=False, indent=2))

    print("\n=== Case C: invalid input (malformed player id) ===")
    print(json.dumps(controller.handle({**INPUT, "player_id": "player1"}), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
