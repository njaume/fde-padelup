"""Builds the prompts the model receives.

What the prompt says (the statuses, the category rule, the data needed) is business
knowledge, so it belongs to the domain. The templates themselves are separate files in
prompts/; they are loaded outside the domain (see src/motor.py) and injected here.
"""

from string import Template

from src.domain.models import Input
from src.domain.player import Player


class PromptBuilder:
    def __init__(self, system_template: str, user_template: str):
        self._system = system_template
        self._user = Template(user_template)

    def build_system(self) -> str:
        return self._system

    def build_user(self, entry: Input, ranking: list[Player]) -> str:
        return self._user.substitute(
            tournament_id=entry.tournament_id,
            tournament_category=entry.tournament_category.value,
            player_id=entry.player_id,
            role=entry.role.value,
            ranking="\n".join(f"{p.id} | {p.name} | {p.category.value}" for p in ranking),
            message=entry.message,
        )
