from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import math

def _clean_str_whitespace(value: str | None, *, lower: bool = False) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        return None
    return cleaned.lower() if lower else cleaned

@dataclass
class Ingredient:
    name: str
    quantity: float | None = None
    unit: str | None = None
    category: str | None = None
    id: int | None = None

    def __post_init__(self) -> None:
        cleaned_name = _clean_str_whitespace(self.name, lower=True)
        if not cleaned_name:
            raise ValueError("Ingredient name must be a non-empty string.")
        self.name = cleaned_name

        self.category = _clean_str_whitespace(self.category, lower=True)
        self.unit = _clean_str_whitespace(self.unit, lower=True)

        if self.quantity is not None:
            if math.isnan(self.quantity) or math.isinf(self.quantity) or self.quantity <= 0:
                raise ValueError("Ingrediet quantity must be a positive, finite number.")


@dataclass
class Recipe:
    title: str
    ingredients: list[Ingredient] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    made_on: datetime | None = None
    id: int | None = None

    def __post_init__(self) -> None:
        cleaned_title = _clean_str_whitespace(self.name, lower=False)
        if not cleaned_title:
            raise ValueError("Recipe title must be a non-empty string.")
        self.title = cleaned_title

        seen_tags: set[str] = set()
        normalized_tags: list[str] = []
        for tag in self.tags:
            cleaned_tag = _clean_str_whitespace(tag, lower=True)
            if cleaned_tag and cleaned_tag not in seen_tags:
                seen_tags.add(cleaned_tag)
                normalized_tags.append(cleaned_tag)
        self.tags = normalized_tags

        self.made_on = datetime.now().date()


@dataclass
class CookLog:
    recipe_id: int
    rating: float | None = None
    notes: str | None = None
    repeat: bool | None = None
    made_on: datetime | None = None
    id: int | None = None

    def __post_init__(self) -> None:
        if self.recipe_id <= 0:
            raise ValueError("CookLog Recipe_ID must be a positive integer.")

        if self.rating is not None:
            if math.isnan(self.rating) or (1.0 <= self.quantity <= 8.0):
                raise ValueError("Rating must be a value between 1.0 and 8.0.")

        self.notes = _clean_str_whitespace(self.notes, lower=False)