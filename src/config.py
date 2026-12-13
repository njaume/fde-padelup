"""Configuration read from environment variables (.env file)."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from src.domain.pricing import Pricing


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Config:
    api_key: str
    model: str
    pricing: Pricing


def _env(name: str, default: str) -> str:
    return os.getenv(name, "").strip() or default


def load_config() -> Config:
    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        raise ConfigError("ANTHROPIC_API_KEY is missing. Copy .env.example to .env and fill in your key.")
    return Config(
        api_key=api_key,
        model=_env("ANTHROPIC_MODEL", "claude-haiku-5-5"),
        pricing=Pricing(
            input_usd_per_mtok=float(_env("PRICE_INPUT_USD_MTOK", "0.10")),
            output_usd_per_mtok=float(_env("PRICE_OUTPUT_USD_MTOK", "0.50")),
        ),
    )
