import pytest
from pydantic import ValidationError

from src.domain.models import Category, Input, Output

INPUT_OK = {"message": "Hola, quiero anotarme", "role": "player", "player_id": "J-001",
            "tournament_id": "T-014", "tournament_category": "6ta"}

OUTPUT_OK = {"status": "confirmed", "detected_players": ["A B", "C D"],
             "missing_fields": [], "player_reply": "Quedaron inscriptos!",
             "requires_human": False, "confidence": 0.9, "reason": "both in ranking"}


def test_valid_input():
    assert Input.model_validate(INPUT_OK).tournament_category is Category.SIXTH


@pytest.mark.parametrize("field,value", [
    ("player_id", "player1"), ("tournament_id", "T-14"), ("role", "spectator"),
    ("tournament_category", "9na"), ("message", "hi"),
])
def test_input_rejects_invalid_values(field, value):
    with pytest.raises(ValidationError):
        Input.model_validate({**INPUT_OK, field: value})


def test_valid_output():
    assert Output.model_validate(OUTPUT_OK).status.value == "confirmed"


@pytest.mark.parametrize("change", [
    {"status": "maybe"},
    {"confidence": 7},
    {"player_reply": "ok"},
    {"detected_players": ["a", "b", "c"]},
    {"status": "missing_data", "missing_fields": []},
    {"status": "under_review", "requires_human": False},
    {"status": "confirmed", "missing_fields": ["schedule"]},
])
def test_output_rejects_invalid(change):
    with pytest.raises(ValidationError):
        Output.model_validate({**OUTPUT_OK, **change})


def test_category_levels():
    assert Category.FOURTH.level > Category.SIXTH.level > Category.EIGHTH.level


def test_prompt_builder_renders_domain_data():
    from src.domain.player import Player
    from src.domain.prompt_builder import PromptBuilder

    builder = PromptBuilder("SYSTEM", "$tournament_id $tournament_category $player_id $role\n$ranking\n$message")
    text = builder.build_user(
        Input.model_validate(INPUT_OK), [Player(id="J-001", name="Lucas Ferreyra", category="6ta")]
    )
    assert builder.build_system() == "SYSTEM"
    assert "T-014 6ta J-001 player" in text and "J-001 | Lucas Ferreyra | 6ta" in text
