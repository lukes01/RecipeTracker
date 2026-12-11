from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class Ingredient:
    name: str
    quantity: float | None = None
    unit: str | None = None
    category: str | None = None
    id: int | None = None

@dataclass
class Recipe:
    title: str
    ingredients: list[Ingredient] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    made_on: datetime | None = None
    id: int | None = None

@dataclass
class CookLog:
    recipe_id: int
    rating: int | None = None
    notes: str | None = None
    repeat: bool | None = None
    made_on: datetime | None = None
    id: int | None = None
