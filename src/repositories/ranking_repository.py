"""Repository interface for the PadelUp ranking.

The service only knows this interface. Today a mock with fictitious data implements it
(`mock_ranking_repository.py`); when PadelUp is integrated (via MCP or any other way)
you write another class with these same methods and swap it in `src/motor.py`.
"""

from typing import Protocol

from src.domain.player import Player


class RankingRepository(Protocol):
    def get_player(self, player_id: str) -> Player | None: ...

    def list_players(self) -> list[Player]: ...
