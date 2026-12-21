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
    category TEXT,
    recipe_id INTEGER NOT NULL,
    FOREIGN KEY (recipe_id) REFERENCES recipes (id) on DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS cook_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id INTEGER NOT NULL,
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
                json.dumps(list(recipe.tags)),
                made_str,
            ),
        )
        recipe_id = int(cursor.lastrowid)

        saved_ingredients: list[Ingredient] = []
        for ing in recipe.ingredients:
            ing_cursor = conn.execute(
                """
                INSERT INTO ingredients (recipe_id, name, quantity, unit, category)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    recipe_id,
                    ing.name,
                    ing.quantity,
                    ing.unit,
                    ing.category,
                ),
            )
            saved_ingredients.append(
                Ingredient(
                    id=int(ing_cursor.lastrowid),
                    name=ing.name,
                    quantity=ing.quantity,
                    unit=ing.unit,
                    category=ing.category,
                    recipe_id=recipe_id
                )
            )

    return Recipe(
        id=recipe_id,
        title=recipe.title,
        ingredients=saved_ingredients,
        tags=set(recipe.tags),
        made_on=_parse_dt(made_str),
    )

def get_recipe(conn: sqlite3.Connection, recipe_id: int) -> Recipe | None:
    """Fetch a single recipe and its ingredients by ID or None if not found."""
    row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if row is None:
        return None
    ing_rows = conn.execute(
        "SELECT * FROM ingredients WHERE recipe_id = ? ORDER BY id ASC",
        (recipe_id,),   
    ).fetchall()

    ingredients = [
        Ingredient(
            id=int(r["id"]),
            recipe_id=int(r["recipe_id"]),
            name=str(r["name"]),
            quantity=r["quantity"],
            unit=r["unit"],
            category=r["category"],
        )
        for r in ing_rows
    ]

    return Recipe(
        id=int(row["id"]),
        title=str(row["title"]),
        ingredients=ingredients,
        made_on=_parse_dt(row["made_on"]),
        tags=set(json.loads(row["tags_json"]))
    )

def update_recipe_title(conn: sqlite3.Connection, recipe_id: int, new_title: str) -> bool:
    """Update a recipe's title; return True if a row is updated."""
    valid_title = Recipe(title=new_title).title
    with conn:
        cursor = conn.execute(
            "UPDATE recipes SET title = ? where id = ?", 
            (valid_title, recipe_id),
        )
        return cursor.rowcount > 0

def delete_recipe(conn: sqlite3.Connection, recipe_id: int) -> bool:
    """Delete a recipe (and cascade to ingredients and cook logs); return True if deleted."""
    with conn:
        cursor = conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    return cursor.rowcount > 0

def add_cook_log(conn: sqlite3.Connection, log: CookLog) -> CookLog:
    """Insert a cook log entry for an existing recipe and return it with its new ID."""
    cooked_str = _format_dt(log.made_on)
    repeat_val = None if log.repeat is None else (1 if log.repeat else 0)
    with conn:
        cursor = conn.execute(
            """
            INSERT INTO cook_logs (recipe_id, made_on, rating, repeat, notes)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                log.recipe_id,
                cooked_str,
                log.rating,
                repeat_val,
                log.notes,
            ),
        )
    return CookLog(
        id=int(cursor.lastrowid),
        recipe_id=log.recipe_id,
        made_on=_parse_dt(cooked_str) or log.made_on,
        rating = log.rating,
        repeat=log.repeat,
        notes = log.notes,
    )

def list_cook_logs_for_recipe(conn: sqlite3.Connection, recipe_id: int) -> list[CookLog]:
    """Return all cook logs for a recipe, newest first."""
    rows = conn.execute(
        "SELECT * FROM cook_logs WHERE recipe_id = ? ORDER BY made_on DESC, id DESC",
        (recipe_id,),
    ).fetchall()

    logs: list[CookLog] = []
    for r in rows:
        raw_repeat = r["repeat"]
        remake = None if raw_repeat is None else bool(raw_repeat)
        logs.append(
            CookLog(
                id=int(r["id"]),
                recipe_id=int(r["recipe_id"]),
                made_on=_parse_dt(r["made_on"]) or date.today(),
                rating=r["rating"],
                repeat=remake,
                notes=r["notes"],
            )
        )
    return logs

def list_recipes(conn: sqlite3.Connection) -> list[Recipe]:
    """Return all the recipes with their ingredients and tags, ordered by title."""
    rows = conn.execute("SELECT id FROM recipes ORDER BY title ASC, id ASC").fetchall()
    recipes: list[Recipe] = []
    for row in rows:
        recipe = get_recipe(conn, int(row["id"]))
        if recipe is not None:
            recipes.append(recipe)
    return recipes

def search_recipes(conn: sqlite3.Connection, *, ingredient: str | None = None, tag: str | None = None, match_all: bool = True) -> list[Recipe]:
    """Find all recipes matching an ingredient name, tag, or both."""
    norm_ing = ingredient.strip().lower() or None if ingredient else None
    norm_tag = tag.strip().lower() or None if tag else None

    if norm_ing is None and norm_tag is None:
        return list_recipes(conn)

    clauses: list[str] = []
    params: list[object] = []

    if norm_ing is not None:
        clauses.append("""EXISTS (SELECT 1 FROM ingredients i WHERE i.recipe_id = r.id AND LOWER(TRIM(i.name)) LIKE ?)""")
        params.append(f"%{norm_ing}%")

    if norm_tag is not None:
        clauses.append("""EXISTS (SELECT 1 FROM json_each(r.tags_json) AS je WHERE LOWER(TRIM(CAST(je.value AS TEXT))) = ?)""")
        params.append(norm_tag)

    joiner = " AND " if match_all else " OR "
    sql = f"""SELECT r.id FROM recipes r WHERE {joiner.join(clauses)} ORDER BY r.title ASC, r.id ASC"""

    try:
        rows = conn.execute(sql, params).fetchall()
    except sqlite3.OperationalError:
        #   Fallback if the SQLite build lacks json_each function.
        all_recipes = list_recipes(conn)
        results: list[Recipe] = []
        for recipe in all_recipes:
            ing_match = norm_ing is not None and any(
                norm_ing in ing.name.strip().lower() for ing in recipe.ingredients
            )
            tag_match = norm_tag is not None and any(t.strip().lower() == norm_tag for t in recipe.tags)
            matched = ((ing_match and tag_match) if (norm_ing is not None and norm_tag is not None and match_all) else (ing_match or tag_match))
            if matched:
                results.append(recipe)
        return results

    recipes: list[Recipe] = []
    for row in rows:
        recipe = get_recipe(conn, int(row["id"]))
        if recipe is not None:
            recipes.append(recipe)
    return recipes

_UNSET = object()

def get_cooklog(conn: sqlite3.Connection, log_id: int) -> CookLog | None:
    """Fetch a single cook log by ID, or None if not found."""
    row = conn.execute("SELECT * FROM cook_logs WHERE id = ?", (log_id,)).fetchone()
    if row is None:
        return None
    raw_repeat = row["repeat"]
    remake = None if raw_repeat is None else bool(raw_repeat)
    return(
        CookLog(id=int(row["id"]), recipe_id=int(row["recipe_id"]), 
                made_on=_parse_dt(row["made_on"]) or date.today(), 
                rating=row["rating"], repeat=remake, notes=row["notes"])
    )

def update_cooklog(conn: sqlite3.Connection, log_id: int, *, rating: float | None | object = _UNSET, 
                   notes: str | None | object = _UNSET, repeat: bool | None | object = _UNSET) -> CookLog | None:
    """Update rating, notes, or repeat on a cook log, returning the updated cook log."""

    existing = get_cooklog(conn, log_id)
    if existing is None:
        return None

    new_rating = existing.rating if rating is _UNSET else rating
    new_notes = existing.notes if notes is _UNSET else notes
    new_repeat = existing.repeat if repeat is _UNSET else repeat

    validated = CookLog(recipe_id=existing.recipe_id, rating=new_rating, notes=new_notes, repeat=new_repeat, made_on=existing.made_on)

    with conn:
        conn.execute("""UPDATE cook_logs SET rating = ?, notes = ?, repeat = ? WHERE id = ?""", (validated.rating, validated.notes, validated.repeat, log_id),)
    
    return get_cooklog(conn, log_id)