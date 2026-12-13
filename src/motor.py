"""Composition root: wires the layers together.

    controller -> service -> repositories     (domain is used by all of them)

This is the only place that knows which concrete repositories are used. To connect the
real PadelUp (PE3), swap MockRankingRepository for a PadelUp-backed implementation here.
(The file is called motor.py because the course assignment requires src/motor.py.)

Quick run:  python -m src.motor
"""

import json
import logging
from pathlib import Path

from src.config import Config, load_config
from src.controllers.registration_controller import RegistrationController
from src.domain.pricing import Pricing
from src.domain.prompt_builder import PromptBuilder
from src.repositories.anthropic_llm_repository import AnthropicLLMRepository
from src.repositories.llm_repository import LLMRepository
from src.repositories.mock_ranking_repository import MockRankingRepository
from src.repositories.ranking_repository import RankingRepository
from src.services.registration_service import RegistrationService


PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"


def load_prompt_builder() -> PromptBuilder:
    """The templates are files (prompts/); they are read here, outside the domain."""
    return PromptBuilder(
        system_template=(PROMPTS_DIR / "system.md").read_text(encoding="utf-8"),
        user_template=(PROMPTS_DIR / "user.md").read_text(encoding="utf-8"),
    )


def build_controller(llm_repository: LLMRepository, pricing: Pricing,
                     ranking_repository: RankingRepository | None = None,
                     prompt_builder: PromptBuilder | None = None) -> RegistrationController:
    service = RegistrationService(
        ranking_repository or MockRankingRepository(),
        llm_repository,
        prompt_builder or load_prompt_builder(),
        pricing,
    )
    return RegistrationController(service)


def build_controller_from_config(cfg: Config) -> RegistrationController:
    return build_controller(AnthropicLLMRepository(cfg.api_key, cfg.model), cfg.pricing)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    controller = build_controller_from_config(load_config())
    response = controller.handle({
        "message": "Hola! Soy Lucas Ferreyra, me quiero anotar con Martín Acosta. Jugamos después de las 18.",
        "role": "player",
        "player_id": "J-001",
        "tournament_id": "T-014",
        "tournament_category": "6ta",
    })
    print(json.dumps(response, ensure_ascii=False, indent=2))
