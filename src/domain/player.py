from pydantic import BaseModel, Field

from src.domain.models import Category


class Player(BaseModel):
    id: str = Field(pattern=r"^J-\d{3}$")
    name: str
    category: Category
