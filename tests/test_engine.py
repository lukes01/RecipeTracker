from __future__ import annotations

import unittest
from datetime import date

from recipe_engine.db import (
    add_cook_log, 
    create_recipe, 
    get_cooklog, 
    get_recipe, 
    init_db, 
    list_cook_logs_for_recipe,
    search_recipes, 
    update_cooklog,
)

from recipe_engine.models import CookLog, Ingredient, Recipe

class RecipeEngineDbTests(unittest.TestCase):
    def setUp(self) -> None:
        #   Fresh in-memory database for each test method.
        import sqlite3
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA FOREIGN_KEYS = ON;")
        init_db(self.conn)

    def tearDown(self) -> None:
        self.conn.close()

    def makeRecipe(self, title: str, ingredients: list[Ingredient] | None = None, tags: set[str] | None = None) -> Recipe:
        return Recipe(title=title, ingredients= ingredients or [], tags = tags or set(), made_on=date(2025, 8, 14),)

    def test_create_and_get_recipe_round_trip(self) -> None:
        recipe = self.makeRecipe(
            title="Frozen French Fry and Leftovers Hash", 
            ingredients= [Ingredient(name="Neutral oil", quantity=3.0, unit="tbsp", category="oil"), 
                          Ingredient(name="Frozen french fries", quantity=32.0, unit="oz", category="frozen"), 
                          Ingredient(name="Leftovers", quantity=4.0, unit="cup", category="leftover"), 
                          Ingredient(name="Egg", quantity=1.0, unit="egg", category="egg")],
            tags=["frozen", "leftovers", "oil", "eggs", "breakfast"],
            )

        saved = create_recipe(self.conn, recipe)
        self.assertIsNotNone(saved.id)
        self.assertEqual(len(saved.ingredients), 4)

        loaded = get_recipe(self.conn, saved.id)
        self.assertIsNotNone(loaded)
        assert loaded is not None

    def test_get_recipe_missing_returns_none(self) -> None:
        self.assertIsNone(get_recipe(self.conn, 9999))

if __name__ == "__main__":
    unittest.main()