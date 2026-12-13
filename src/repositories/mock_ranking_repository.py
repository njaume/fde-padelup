"""Test implementation of the ranking: fictitious players read from a JSON file."""

import json
from pathlib import Path

from src.domain.player import Player

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "ranking_mock.json"


class MockRankingRepository:
    def __init__(self, path: Path = DEFAULT_PATH):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self._players = [Player.model_validate(d) for d in data]

    def get_player(self, player_id: str) -> Player | None:
        return next((p for p in self._players if p.id == player_id), None)

    def list_players(self) -> list[Player]:
        return list(self._players)
