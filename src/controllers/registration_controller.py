"""Registration controller: the entry point.

It receives the raw payload, checks its format against Input, calls the service and
builds the final response. It has no business logic.
"""

import logging
from dataclasses import asdict

from pydantic import ValidationError

from src.domain.models import Input
from src.domain.result import RegistrationResult
from src.services.registration_service import RegistrationService

log = logging.getLogger("controller")


class RegistrationController:
    def __init__(self, service: RegistrationService):
        self._service = service

    def handle(self, payload: dict) -> dict:
        try:
            entry = Input.model_validate(payload)
        except ValidationError as e:
            fields = [
                {"field": ".".join(str(p) for p in err["loc"]), "reason": err["msg"]}
                for err in e.errors()
            ]
            log.warning("invalid input, fields: %s", [f["field"] for f in fields])
            return {"ok": False, "error": {"type": "invalid_input", "failed_fields": fields}}

        return self._to_response(self._service.register_tournament_team(entry))

    @staticmethod
    def _to_response(result: RegistrationResult) -> dict:
        response: dict = {"ok": result.ok}
        if result.ok:
            response["output"] = result.output.model_dump(mode="json")
        else:
            response["error"] = result.error
        response["attempts"] = result.attempts
        response["metering"] = asdict(result.metering)
        return response
