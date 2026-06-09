from datetime import date

from sqlalchemy.orm import Session, joinedload

from src.db.models import Expense


class ExpenseRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, expense: Expense) -> Expense:
        self.db.add(expense)
        self.db.flush()
        return expense

    def get(self, expense_id: int) -> Expense | None:
        return (
            self.db.query(Expense)
            .options(joinedload(Expense.category))
            .filter(Expense.id == expense_id)
            .first()
        )

    def list(
        self,
        skip: int = 0,
        limit: int = 100,
        year: int | None = None,
        category_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[Expense]:
        query = self.db.query(Expense).options(joinedload(Expense.category))
        query = self._apply_filters(query, year, category_id, date_from, date_to)
        return query.order_by(Expense.date.desc(), Expense.id.desc()).offset(skip).limit(limit).all()

    def count(
        self,
        year: int | None = None,
        category_id: int | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> int:
        query = self.db.query(Expense)
        query = self._apply_filters(query, year, category_id, date_from, date_to)
        return query.count()

    def delete(self, expense: Expense) -> None:
        self.db.delete(expense)

    def _apply_filters(self, query, year, category_id, date_from, date_to):
        if year is not None:
            query = query.filter(Expense.date >= date(year, 1, 1), Expense.date <= date(year, 12, 31))
        if category_id is not None:
            query = query.filter(Expense.category_id == category_id)
        if date_from is not None:
            query = query.filter(Expense.date >= date_from)
        if date_to is not None:
            query = query.filter(Expense.date <= date_to)
        return query
