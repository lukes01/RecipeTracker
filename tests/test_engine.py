from __future__ import annotations

import unittest
from datetime import date
import sqlite3
import tempfile
from pathlib import Path

from recipe_engine.db import (
    add_cook_log, 
    create_recipe, 
    delete_recipe,
    get_connection,
    get_cooklog, 
    get_recipe, 
    init_db, 
    list_cook_logs_for_recipe,
    list_recipes,
    search_recipes, 
    update_cooklog,
    update_recipe_title,
)

from recipe_engine.models import CookLog, Ingredient, Recipe

class RecipeEngineDbTests(unittest.TestCase):
    def setUp(self) -> None:
        #   Fresh in-memory database for each test method.
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA FOREIGN_KEYS = ON;")
        init_db(self.conn)

    def tearDown(self) -> None:
        self.conn.close()

    def _makeRecipe(self, title: str, ingredients: list[Ingredient] | None = None, tags: set[str] | None = None) -> Recipe:
        return Recipe(title=title, ingredients= ingredients or [], tags = tags or set(), made_on=date(2025, 8, 14),)

    def test_create_and_get_recipe_round_trip(self) -> None:
        recipe = self._makeRecipe(
            title="Frozem French Fry and Leftovers Hash", 
            ingredients= [Ingredient(name="Neutral oil", quantity=3.0, unit="tbsp", category="oil"), 
                          Ingredient(name="Frozen french fries", quantity=32.0, unit="oz", category="frozen"), 
                          Ingredient(name="Leftovers", quantity=4.0, unit="cup", category="leftover"), 
                          Ingredient(name="Egg", quantity=1.0, unit="egg", category="egg")],
            tags= {"frozen", "leftovers", "oil", "eggs", "breakfast"},
            )

        saved = create_recipe(self.conn, recipe)
        self.assertIsNotNone(saved.id)
        assert saved.id is not None
        self.assertEqual(len(saved.ingredients), 4)

        loaded = get_recipe(self.conn, saved.id)
        self.assertIsNotNone(loaded)
        assert loaded is not None
        self.assertEqual(loaded.title, "Frozem French Fry and Leftovers Hash")
        self.assertEqual(loaded.tags, {"frozen", "leftovers", "oil", "eggs", "breakfast"})
        self.assertEqual([i.name for i in loaded.ingredients], ["neutral oil", "frozen french fries", "leftovers", "egg"])
        self.assertEqual(loaded.ingredients[0].quantity, 3.0)

    def test_recipe_search_by_ingredient_and_tag(self) -> None:
        r1 = create_recipe(self.conn, self._makeRecipe(
            title="Cheeseburger", ingredients=[Ingredient(name="buns"), Ingredient(name="hamburger"), Ingredient(name="american cheese")], 
            tags={"lunch", "grill", "cheese", "weeknight", "american"},))
        r2 = create_recipe(self.conn, self._makeRecipe(
            title="Grilled Cheese", ingredients=[Ingredient(name="bread"), Ingredient(name="american cheese")], tags={"sandwich", "lunch", "cheese"},))
        r3 = create_recipe(self.conn, self._makeRecipe(title="Sheet Pan Salmon", ingredients=[Ingredient(name="salmon")], tags={"fish", "weeknight"}),)

        by_ing = search_recipes(self.conn, ingredient="american cheese")
        self.assertEqual({r.id for r in by_ing}, {r1.id, r2.id})

        by_tag = search_recipes(self.conn, tag="weeknight")
        self.assertEqual({r.id for r in by_tag}, {r1.id, r3.id})

        match_all = search_recipes(self.conn, ingredient="american cheese", tag="weeknight", match_all=True)
        self.assertEqual([r.id for r in match_all], [r1.id])

        match_any = search_recipes(self.conn, ingredient="salmon", tag="sandwich", match_all=False)
        self.assertEqual({r.id for r in match_any}, {r2.id, r3.id})

        match_none = search_recipes(self.conn, ingredient="salmon", tag="sandwich", match_all=True)
        self.assertEqual({r.id for r in match_none}, set([]))

    def test_update_recipe_title(self) -> None:
        #   Test renaming of recipe names.
        toast_rec = create_recipe(self.conn, Recipe("Tosat", ingredients=[Ingredient(name="Bread")], made_on=date.today()))
        assert toast_rec.id is not None
        self.assertIsNotNone(toast_rec)
        self.assertEqual(toast_rec.title, "Tosat")

        spell_check = update_recipe_title(self.conn, toast_rec.id, "Toast")
        self.assertTrue(spell_check)
        assert spell_check is True

        fixed = get_recipe(self.conn, toast_rec.id)
        self.assertIsNotNone(fixed)
        assert fixed is not None
        self.assertEqual(fixed.title, "Toast")

        #   Test blank/empty recipe titles.
        air = create_recipe(self.conn, Recipe("Air", ingredients=[Ingredient(name="Air")], made_on=date.today()))
        self.assertIsNotNone(air)
        assert air.id is not None
        self.assertEqual(air.title, "Air")

        for bad_title in ("", "   "):
            with self.assertRaises(ValueError):
                update_recipe_title(self.conn, air.id, bad_title)

        unchanged = get_recipe(self.conn, air.id)
        self.assertIsNotNone(unchanged)
        assert unchanged.id is not None
        self.assertEqual(unchanged.title, "Air")

        #   Test non_existing recipe.
        self.assertFalse(update_recipe_title(self.conn, air.id+1, "Anything"))

    def test_get_recipe_missing_returns_none(self) -> None:
        self.assertIsNone(get_recipe(self.conn, 9999))

    def test_update_cooklog_rating_and_notes(self) -> None:
        recipe = create_recipe(self.conn, self._makeRecipe(title="Pasta"))
        assert recipe.id is not None

        no_logs = list_cook_logs_for_recipe(self.conn, recipe.id)
        self.assertEqual(no_logs, [])

        log = add_cook_log(self.conn, CookLog(recipe_id=recipe.id, rating=2.1, notes="Add salt to water.", repeat=True, made_on=date.today(),),)
        assert log.id is not None

        #   Test for non-negative recipe ID
        with self.assertRaises(ValueError):
            add_cook_log(self.conn, CookLog(recipe_id=-1, rating=2.1, notes="Add salt to water.", repeat=True, made_on=date.today(),),)

        #   Test for non-existant recipe
        with self.assertRaises(sqlite3.IntegrityError):
            add_cook_log(self.conn, CookLog(recipe_id=recipe.id+1, rating=2.1, notes="Add salt to water.", repeat=True, made_on=date.today(),),)


        updated = update_cooklog(self.conn, log.id, rating=6.7, notes="Needs sauce.",)
        self.assertIsNotNone(updated)
        self.assertEqual(updated.rating, 6.7)
        self.assertEqual(updated.notes, "Needs sauce.")
        self.assertTrue(updated.repeat)

        #   Clear notes
        cleared = update_cooklog(self.conn, log.id, notes=None)
        self.assertIsNotNone(cleared)
        self.assertEqual(cleared.rating, 6.7)
        self.assertIsNone(cleared.notes)

        logs = list_cook_logs_for_recipe(self.conn, recipe.id)
        self.assertEqual(len(logs), 1)
        self.assertEqual(get_cooklog(self.conn, log.id), cleared)

    def test_update_cooklog_reject_invalid_rating(self) -> None:
        recipe = create_recipe(self.conn, self._makeRecipe(title="Stir Fry"))
        assert recipe.id is not None
        
        log = add_cook_log(self.conn, CookLog(recipe_id=recipe.id, made_on=date.today(), rating=4.0,),)
        assert log.id is not None

        with self.assertRaises(ValueError):
            update_cooklog(self.conn, log.id, rating=10.0)

    def test_list_recipe(self) -> None:
        self.assertEqual(list_recipes(self.conn), [])
        toast_rec = create_recipe(self.conn, Recipe("Toast", ingredients=[Ingredient(name="Bread")], made_on=date.today()))
        self.assertIsNotNone(toast_rec.id)
        egg_rec = create_recipe(self.conn, self._makeRecipe(title="Scrambled Eggs", ingredients=[Ingredient(name="egg", quantity=3, unit="egg", category="egg")], tags={"breakfast", "egg"}))
        self.assertIsNotNone(egg_rec.id)
        recipes = list_recipes(self.conn)
        self.assertEqual(len(recipes), 2)
        self.assertEqual(recipes[0].title, "Scrambled Eggs")
        
    def test_delete_recipe(self) -> None:
        toast_rec = create_recipe(self.conn, Recipe("Toast", ingredients=[Ingredient(name="Bread")], made_on=date.today()))
        self.assertIsNotNone(toast_rec.id)
        del_rec = create_recipe(self.conn, self._makeRecipe(title="Scrambled Eggs", ingredients=[Ingredient(name="egg", quantity=3, unit="egg", category="egg")], tags={"breakfast", "egg"}))
        self.assertIsNotNone(del_rec.id)
        self.assertEqual(del_rec.title, "Scrambled Eggs")
        self.assertEqual(len(del_rec.ingredients), 1)
        self.assertEqual([i.name for i in del_rec.ingredients], ["egg"])
        self.assertEqual(del_rec.tags, {"breakfast", "egg"})
        log = add_cook_log(self.conn, CookLog(del_rec.id, rating=6.7, repeat=False, made_on=date(2002, 12, 16)))
        self.assertIsNotNone(log.id)

        isDel = delete_recipe(self.conn, del_rec.id)
        self.assertTrue(isDel)
        self.assertIsNone(get_recipe(self.conn, del_rec.id))
        reDel = delete_recipe(self.conn, del_rec.id)
        self.assertFalse(reDel)

        #   Check deletion cascades to cook logs.
        self.assertEqual(list_cook_logs_for_recipe(self.conn, del_rec.id), [])
        self.assertIsNone(get_cooklog(self.conn, log.id))

        #   Check deletion cascades to ingredients.
        ing_rows = self.conn.execute("SELECT * FROM ingredients WHERE recipe_id = ?", (del_rec.id,)).fetchall()
        self.assertEqual(ing_rows, [])

        emp_list = search_recipes(self.conn, ingredient="egg", tag="breakfast", match_all=False)
        self.assertEqual(emp_list, [])

        full_recipes = list_recipes(self.conn)
        self.assertEqual(len(full_recipes), 1)
        self.assertEqual(full_recipes[0].id, toast_rec.id)

    def test_get_connection(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            db_file = Path(tmpdir) / "recipes.db"
            conn = get_connection(db_file)
            try:
                self.assertTrue(db_file.exists())
                self.assertIs(conn.row_factory, sqlite3.Row)

                fake_row = conn.execute("PRAGMA foreign_keys;").fetchone()
                self.assertIsNotNone(fake_row)
                self.assertEqual(fake_row[0], 1)

                sample = conn.execute("SELECT 42 AS answer").fetchone()
                self.assertEqual(sample["answer"], 42)
            finally:
                conn.close()
        
if __name__ == "__main__":
    unittest.main()