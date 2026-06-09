import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.db.models import Base
from src.models.category import CategoryCreate
from src.models.expense import ExpenseCreate, ExpenseUpdate
from src.services.category_service import CategoryService
from src.services.expense_service import ExpenseService
from src.services.receipt_parsers import (
    FallbackReceiptParser,
    FreshCoReceiptParser,
    ReceiptParserRegistry,
    ShoppersDrugMartReceiptParser,
)


class ServiceTestCase(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)
        self.db = TestingSession()
        self.categories = CategoryService(self.db)
        self.expenses = ExpenseService(self.db)

    def tearDown(self):
        self.db.close()

    def test_uncategorized_is_seeded_as_protected(self):
        category = self.categories.ensure_uncategorized_exists()

        self.assertEqual(category.name, "Uncategorized")
        self.assertTrue(category.is_protected)

    def test_expense_defaults_to_uncategorized_and_cad(self):
        expense = self.expenses.create_expense(
            ExpenseCreate(amount=12.34, description="Tomatoes")
        )

        self.assertEqual(expense.amount, 12.34)
        self.assertEqual(expense.currency, "CAD")
        self.assertEqual(expense.category.name, "Uncategorized")

    def test_category_delete_moves_expenses_to_uncategorized(self):
        groceries = self.categories.create_category(CategoryCreate(name="Groceries"))
        expense = self.expenses.create_expense(
            ExpenseCreate(amount=5.25, category_id=groceries.id, description="Milk")
        )

        deleted = self.categories.delete_category(groceries.id)
        updated_expense = self.expenses.get_expense(expense.id)

        self.assertTrue(deleted)
        self.assertEqual(updated_expense.category.name, "Uncategorized")

    def test_expense_update_changes_amount_and_category(self):
        groceries = self.categories.create_category(CategoryCreate(name="Groceries"))
        dining = self.categories.create_category(CategoryCreate(name="Dining"))
        expense = self.expenses.create_expense(
            ExpenseCreate(amount=5.25, category_id=groceries.id, description="Milk")
        )

        updated = self.expenses.update_expense(
            expense.id,
            ExpenseUpdate(amount=7.5, category_id=dining.id, description="Lunch"),
        )

        self.assertEqual(updated.amount, 7.5)
        self.assertEqual(updated.description, "Lunch")
        self.assertEqual(updated.category.name, "Dining")


class ReceiptParserTestCase(unittest.TestCase):
    def test_freshco_parser_extracts_total_and_items(self):
        text = """FreshCo
2026-06-09
BANANAS 2.49
MILK 5.99
TOTAL 8.48
"""
        draft = ReceiptParserRegistry().parse(text)

        self.assertEqual(draft.store_key, "freshco")
        self.assertEqual(draft.merchant_name, "FreshCo")
        self.assertEqual(draft.draft_expense.amount, 8.48)
        self.assertEqual(len(draft.items), 2)

    def test_shoppers_parser_matches_common_header(self):
        text = """SHOPPERS DRUG MART
06/09/2026
VITAMINS 14.99
HST 1.95
TOTAL 16.94
"""
        draft = ReceiptParserRegistry().parse(text)

        self.assertEqual(draft.store_key, "shoppers_drug_mart")
        self.assertEqual(draft.merchant_name, "Shoppers Drug Mart")
        self.assertEqual(draft.draft_expense.currency, "CAD")
        self.assertEqual(draft.draft_expense.amount, 16.94)

    def test_fallback_parser_handles_restaurant_receipt(self):
        text = """Queen West Cafe
2026-06-09
Burger 18.00
Tip 3.00
Total 21.00
"""
        draft = FallbackReceiptParser().parse(text)

        self.assertEqual(draft.store_key, "unknown")
        self.assertEqual(draft.merchant_name, "Queen West Cafe")
        self.assertEqual(draft.draft_expense.amount, 21.00)


if __name__ == "__main__":
    unittest.main()
