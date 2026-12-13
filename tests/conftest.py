import json

from src.domain.errors import LLMError  # noqa: F401  (re-exported for the tests)
from src.domain.llm_response import LLMResponse

INPUT = {"message": "Soy Lucas Ferreyra, me anoto con Martín Acosta. Jugamos a la tarde.",
         "role": "player", "player_id": "J-001", "tournament_id": "T-014",
         "tournament_category": "6ta"}

OUTPUT_OK = {"status": "confirmed", "detected_players": ["Lucas Ferreyra", "Martín Acosta"],
             "missing_fields": [], "player_reply": "Quedaron inscriptos!",
             "requires_human": False, "confidence": 0.95, "reason": "both in ranking"}


class FakeLLMRepository:
    """Returns saved responses in order; if one is an exception, it raises it."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []

    def generate(self, system, messages):
        self.calls.append(list(messages))
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def resp(obj, tin=1000, tout=100):
    text = obj if isinstance(obj, str) else json.dumps(obj)
    return LLMResponse(text=text, input_tokens=tin, output_tokens=tout)
