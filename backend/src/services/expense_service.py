from datetime import date

from sqlalchemy.orm import Session

from src.core.config import get_settings
from src.db.models import Expense as ExpenseModel
from src.models.expense import Expense, ExpenseCreate, ExpenseList, ExpenseUpdate
from src.repositories.category_repository import CategoryRepository
from src.repositories.expense_repository import ExpenseRepository
from src.services.category_service import CategoryService
from src.utils.money import amount_to_cents, cents_to_amount


class ExpenseService:
    def __init__(self, db: Session):
        self.db = db
        self.expenses = ExpenseRepository(db)
        self.categories = CategoryRepository(db)
        self.settings = get_settings()

    def create_expense(self, expense: ExpenseCreate) -> Expense:
        category_id = self._resolve_category_id(expense.category_id)
        db_expense = ExpenseModel(
            amount_cents=amount_to_cents(expense.amount),
            currency=(expense.currency or self.settings.default_currency).upper(),
            description=expense.description,
            date=expense.date,
            category_id=category_id,
            receipt_id=expense.receipt_id,
        )
        self.expenses.create(db_expense)
        self.db.commit()
        self.db.refresh(db_expense)
        return self._to_schema(db_expense)

    def get_expenses(
        self,
        skip: int = 0,
        limit: int = 100,
        year: int | None = None,
        category_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> ExpenseList:
        items = self.expenses.list(skip, limit, year, category_id, date_from, date_to)
        total = self.expenses.count(year, category_id, date_from, date_to)
        return ExpenseList(items=[self._to_schema(expense) for expense in items], total=total)

    def get_expense(self, expense_id: int) -> Expense | None:
        expense = self.expenses.get(expense_id)
        return self._to_schema(expense) if expense else None

    def update_expense(self, expense_id: int, expense: ExpenseUpdate) -> Expense | None:
        db_expense = self.expenses.get(expense_id)
        if not db_expense:
            return None

        update_data = expense.model_dump(exclude_unset=True)
        if "amount" in update_data and update_data["amount"] is not None:
            db_expense.amount_cents = amount_to_cents(update_data["amount"])
        if "currency" in update_data and update_data["currency"] is not None:
            db_expense.currency = update_data["currency"].upper()
        if "description" in update_data:
            db_expense.description = update_data["description"]
        if "date" in update_data and update_data["date"] is not None:
            db_expense.date = update_data["date"]
        if "category_id" in update_data:
            db_expense.category_id = self._resolve_category_id(update_data["category_id"])
        if "receipt_id" in update_data:
            db_expense.receipt_id = update_data["receipt_id"]

        self.db.commit()
        self.db.refresh(db_expense)
        return self._to_schema(db_expense)

    def delete_expense(self, expense_id: int) -> bool:
        expense = self.expenses.get(expense_id)
        if not expense:
            return False
        self.expenses.delete(expense)
        self.db.commit()
        return True

    def _resolve_category_id(self, category_id: int | None) -> int:
        if category_id:
            category = self.categories.get(category_id)
            if not category:
                raise ValueError("Category not found")
            return category.id

        return CategoryService(self.db).ensure_uncategorized_exists_orm().id

    @staticmethod
    def _to_schema(expense: ExpenseModel) -> Expense:
        return Expense(
            id=expense.id,
            amount=cents_to_amount(expense.amount_cents),
            currency=expense.currency,
            description=expense.description,
            date=expense.date,
            category_id=expense.category_id,
            category=(
                {"id": expense.category.id, "name": expense.category.name}
                if expense.category
                else None
            ),
            receipt_id=expense.receipt_id,
        )
