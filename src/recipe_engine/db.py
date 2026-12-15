from __future__ import annotations

import json
import sqlite3
from datetime import date
from pathlib import Path

from recipe_engine.models import CookLog, Ingredient, Recipe

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS recipes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    tags_json TEXT NOT NULL DEFAULT '[]',
    made_on TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ingredients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    quantity REAL,
    unit TEXT,
    category TEXT
);

CREATE TABLE IF NOT EXISTS cook_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id TEXT NOT NULL,
    rating  REAL,
    notes   TEXT,
    repeat  INTEGER,
    made_on TEXT NOT NULL,
    FOREIGN KEY (recipe_id) REFERENCES recipes (id) ON DELETE CASCADE
);
"""

def get_connection(db_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys and dict-like row access."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db(conn: sqlite3.Connection) -> None:
    """Create tables if they do not already exist."""
    conn.executescript(SCHEMA_SQL)
    conn.commit()

def _parse_dt(value: str | None) -> date | None:
    if value is None:
        return None
    return date.fromisoformat(value)

def _format_dt(value: date | None) -> str:
    d = value if value is not None else date.today()
    return d.isoformat()

def create_recipe(conn: sqlite3.Connection, recipe: Recipe) -> Recipe:
    """Insert a recipe and its ingredients into SQLite;  return Recipe with IDs set."""
    made_str = _format_dt(recipe.made_on)
    with conn:
        cursor = conn.execute(
            """
            INSERT INTO recipes (title, tags_json, made_on)
            VALUES (?, ?, ?)
            """,
            (
                recipe.title,
                json.dumps(recipe.tags),
                made_str,
            ),
        )
        recipe_id = int(cursor.lastrowid)

        saved_ingredients: list[Ingredient] = []
        for ing in recipe.ingredients:
            ing_cursor = conn.execute(
                """
                INSERT INTO ingregients (name, quantity, unit, category)
                VALUES (?, ?, ?, ?)
                """,
                (
                ),
            )
            saved_ingredients.append(
                Ingredient(
                    id=int(ing_cursor.lastrowid),
                    name=ing.name,
                    quantity=ing.quantity,
                    unit=ing.unit,
                    category=ing.category,
                )
            )

    return Recipe(
        id=recipe_id,
        title=recipe.title,
        ingredietns=saved_ingredients,
        tags=list(recipe.tags),
        made_on=_parse_dt(made_str),
    )