from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, date
import math

#Removes excess whitespace from a string or returns None.
def _clean_str_whitespace(value: str | None, *, lower: bool = False) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.strip().split())
    if not cleaned:
        return None
    return cleaned.lower() if lower else cleaned

@dataclass
class Ingredient:
    name: str                       # Name of ingredient
    quantity: float | None = None   # Amount of ingredient
    unit: str | None = None         # Unit of measurement
    category: str | None = None     # Primary key assigned on SQLite insert
    id: int | None = None           # Primary key assigned on SQLite insert
    recipe_id: int | None = None

    def __post_init__(self) -> None:
        #   Cleans ingredient name of extra whitespace.
        cleaned_name = _clean_str_whitespace(self.name, lower=True)
        if not cleaned_name:
            raise ValueError("Ingredient name must be a non-empty string.")
        self.name = cleaned_name

        #   Cleans ingredient category of extra whitespace.
        self.category = _clean_str_whitespace(self.category, lower=True)
        
        #   Cleans ingredient unit of extra whitespace.
        self.unit = _clean_str_whitespace(self.unit, lower=True)

        #Ensures quantity of ingredient is a valid value.
        if self.quantity is not None:
            if math.isnan(self.quantity) or math.isinf(self.quantity) or self.quantity <= 0:
                raise ValueError("Ingrediet quantity must be a positive, finite number.")


@dataclass
class Recipe:
    title: str                                                  # Name of recipe
    ingredients: list[Ingredient] = field(default_factory=list) # List of ingredients
    tags: set[str] = field(default_factory=set)               # Tags to categorize recipes
    made_on: date | None = None                             # Day made on (YYYY-MM-DD)
    id: int | None = None                                       # Primary key assigned on SQLite insert

    def __post_init__(self) -> None:
        #   Cleans recipe title from extra whitespaces.
        cleaned_title = _clean_str_whitespace(self.title, lower=False)
        if not cleaned_title:
            raise ValueError("Recipe title must be a non-empty string.")
        self.title = cleaned_title

        #   Creates a set of unique tags for each categorizing recipes
        normalized_tags: set[str] = set()
        for tag in self.tags:
            cleaned_tag = _clean_str_whitespace(tag, lower=True)
            if cleaned_tag:
                normalized_tags.add(cleaned_tag)
        self.tags = normalized_tags

        #   Saves day as YYYY-MM-DD
        if self.made_on is None:
            self.made_on = datetime.today()


@dataclass
class CookLog:
    recipe_id: int                  # Foreign key pointing to recipe
    rating: float | None = None     # Rating out from 1 to 8
    notes: str | None = None        # Notes for the recipe
    repeat: bool | None = None      # Would I make again
    made_on: date | None = None # Day made (YYYY-MM-DD)
    id: int | None = None           # Primary key assigned on SQLite insert

    def __post_init__(self) -> None:
        if self.recipe_id <= 0:
            raise ValueError("CookLog Recipe_ID must be a positive integer.")

        #   Ensures all recipes have a valid rating.
        if self.rating is not None:
            if math.isnan(self.rating) or not (1.0 <= self.rating <= 8.0):
                raise ValueError("Rating must be a value between 1.0 and 8.0.")

        #   Removes excess whitespace from notes section.
        self.notes = _clean_str_whitespace(self.notes, lower=False)

        #   Saves day as YYYY-MM-DD
        if self.made_on is None:
            self.made_on = datetime.today()