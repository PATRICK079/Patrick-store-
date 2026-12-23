"""Offline regression tests. No store credentials or external database required."""
import os
import unittest
from unittest.mock import patch

os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

from fastapi import HTTPException, Response
from sqlalchemy.exc import SQLAlchemyError

import main
from db import Base, Category, Product, Session, engine


class CatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert engine.url.database == ":memory:"
        Base.metadata.create_all(engine)
        with Session.begin() as db:
            db.add_all([Category(id=1, name="Tea"), Category(id=2, name="Coffee")])
            db.flush()
            for i, name in enumerate(["100% green", "Green tea", "Espresso"], 1):
                db.add(Product(id=i, name=name, price="4.50", quantity=i,
                               category_id=1 if i < 3 else 2))

    def test_health(self):
        self.assertEqual(main.health(Response()), {"status": "ok"})

    def test_database_failure(self):
        response = Response()
        with patch.object(main, "Session", side_effect=SQLAlchemyError()), self.assertLogs("uvicorn.error"):
            self.assertEqual(main.health(response), {"status": "unavailable"})
        self.assertEqual(response.status_code, 503)

    def test_search_and_category(self):
        self.assertEqual(main.categories(), ["Coffee", "Tea"])
        self.assertEqual([p["id"] for p in main.products("GREEN", "Tea")], [1, 2])
        self.assertEqual(main.products("green", "Coffee"), [])
        self.assertEqual([p["id"] for p in main.products("%", "")], [1])

    def test_details_exclude_self_and_other_categories(self):
        result = main.product_details(1)
        self.assertEqual(result["product"]["price"], "4.50")
        self.assertEqual([p["id"] for p in result["related"]], [2])

    def test_unknown_product(self):
        with self.assertRaises(HTTPException) as error:
            main.product_details(100)
        self.assertEqual(error.exception.status_code, 404)
