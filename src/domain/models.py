"""Data contract of the engine: what goes in and what must come out.

It comes from user story H1 of PE1: "As a player, I want to register my pair via
WhatsApp giving my partner and my schedule, so I know right away whether we are
registered, rejected or under review, without waiting for the organizer".
"""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Role(str, Enum):
    player = "player"
    organizer = "organizer"


class Category(str, Enum):
    """Circuit categories, from the lowest (8va) to the highest (1ra)."""

    EIGHTH = "8va"
    SEVENTH = "7ma"
    SIXTH = "6ta"
    FIFTH = "5ta"
    FOURTH = "4ta"
    THIRD = "3ra"
    SECOND = "2da"
    FIRST = "1ra"

    @property
    def level(self) -> int:
        """Higher = higher category. A player cannot play in a category whose level
        is lower than their own."""
        return list(Category).index(self) + 1


class RegistrationStatus(str, Enum):
    confirmed = "confirmed"
    rejected = "rejected"
    under_review = "under_review"
    missing_data = "missing_data"
    off_topic = "off_topic"


class MissingField(str, Enum):
    partner = "partner"
    schedule = "schedule"


class Input(BaseModel):
    """What the engine receives for every WhatsApp message."""

    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=5, max_length=1000)
    role: Role
    player_id: str = Field(pattern=r"^J-\d{3}$")
    tournament_id: str = Field(pattern=r"^T-\d{3}$")
    tournament_category: Category


class Output(BaseModel):
    """What the model must return, validated field by field."""

    model_config = ConfigDict(extra="forbid")

    status: RegistrationStatus
    detected_players: list[str] = Field(max_length=2)
    missing_fields: list[MissingField]
    player_reply: str = Field(min_length=10, max_length=500)
    requires_human: bool
    confidence: float = Field(ge=0, le=1)
    reason: str = Field(min_length=5, max_length=300)

    @model_validator(mode="after")
    def fields_are_consistent(self) -> "Output":
        if self.status == RegistrationStatus.missing_data and not self.missing_fields:
            raise ValueError("status missing_data requires missing_fields")
        if self.status == RegistrationStatus.confirmed and self.missing_fields:
            raise ValueError("a confirmed registration cannot have missing_fields")
        if self.status == RegistrationStatus.under_review and not self.requires_human:
            raise ValueError("status under_review requires requires_human=true")
        if self.status == RegistrationStatus.off_topic and self.requires_human:
            raise ValueError("status off_topic must not be routed to a human")
        return self
