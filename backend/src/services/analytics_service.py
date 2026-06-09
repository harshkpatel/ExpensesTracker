from collections import defaultdict
from datetime import date, timedelta
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from src.db.models import Category as CategoryModel
from src.db.models import Expense as ExpenseModel
from src.utils.money import cents_to_amount


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def get_summary(self, time_range: Optional[str] = "month") -> dict:
        query = self.db.query(ExpenseModel).options(joinedload(ExpenseModel.category))
        start_date = self._start_date_for_range(time_range)
        if start_date:
            query = query.filter(ExpenseModel.date >= start_date)

        expenses = query.order_by(ExpenseModel.date.desc(), ExpenseModel.id.desc()).all()
        total_cents = sum(expense.amount_cents for expense in expenses)

        return {
            "total_expenses": cents_to_amount(total_cents),
            "currency": self._currency(expenses),
            "category_breakdown": self._category_breakdown(expenses),
            "monthly_trend": self._monthly_trend(expenses),
            "weekly_trend": self._weekly_trend(expenses),
            "daily_trend": self._daily_trend(expenses),
            "recent_expenses": [self._recent_expense(expense) for expense in expenses[:5]],
            "optimization_suggestions": self._optimization_suggestions(expenses, total_cents),
        }

    def _start_date_for_range(self, time_range: Optional[str]) -> date | None:
        today = date.today()
        if time_range == "week":
            return today - timedelta(days=6)
        if time_range == "month":
            return today - timedelta(days=29)
        if time_range == "year":
            return today - timedelta(days=364)
        return None

    def _currency(self, expenses: list[ExpenseModel]) -> str:
        return expenses[0].currency if expenses else "CAD"

    def _category_breakdown(self, expenses: list[ExpenseModel]) -> list[dict]:
        totals: dict[tuple[int | None, str], int] = defaultdict(int)
        for expense in expenses:
            category_name = expense.category.name if expense.category else "Uncategorized"
            totals[(expense.category_id, category_name)] += expense.amount_cents
        return [
            {
                "category_id": category_id,
                "category": category,
                "total": cents_to_amount(total),
            }
            for (category_id, category), total in sorted(totals.items(), key=lambda item: item[1], reverse=True)
        ]

    def _monthly_trend(self, expenses: list[ExpenseModel]) -> list[dict]:
        totals: dict[str, int] = defaultdict(int)
        for expense in expenses:
            totals[expense.date.strftime("%Y-%m")] += expense.amount_cents
        return [
            {"month": month, "total": cents_to_amount(total)}
            for month, total in sorted(totals.items())
        ]

    def _weekly_trend(self, expenses: list[ExpenseModel]) -> list[dict]:
        totals: dict[date, int] = defaultdict(int)
        for expense in expenses:
            week_start = expense.date - timedelta(days=expense.date.weekday())
            totals[week_start] += expense.amount_cents
        return [
            {
                "week_start": week_start.isoformat(),
                "week_end": (week_start + timedelta(days=6)).isoformat(),
                "total": cents_to_amount(total),
            }
            for week_start, total in sorted(totals.items())
        ]

    def _daily_trend(self, expenses: list[ExpenseModel]) -> list[dict]:
        totals: dict[date, int] = defaultdict(int)
        for expense in expenses:
            totals[expense.date] += expense.amount_cents
        return [
            {"date": day.isoformat(), "total": cents_to_amount(total)}
            for day, total in sorted(totals.items())
        ]

    def _recent_expense(self, expense: ExpenseModel) -> dict:
        return {
            "id": expense.id,
            "amount": cents_to_amount(expense.amount_cents),
            "currency": expense.currency,
            "category": expense.category.name if expense.category else "Uncategorized",
            "description": expense.description,
            "date": expense.date.isoformat(),
        }

    def _optimization_suggestions(self, expenses: list[ExpenseModel], total_cents: int) -> list[str]:
        if not expenses or total_cents <= 0:
            return ["Not enough data to generate suggestions."]

        category_totals = self._category_breakdown(expenses)
        top_category = category_totals[0]
        if top_category["total"] / cents_to_amount(total_cents) > 0.5:
            return [f"{top_category['category']} is more than half of this period's spending."]
        return ["Your spending looks balanced for the selected period."]
