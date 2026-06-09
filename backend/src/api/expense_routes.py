from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.expense import Expense, ExpenseCreate, ExpenseList, ExpenseUpdate
from src.services.expense_service import ExpenseService

router = APIRouter()


@router.post("/expenses", response_model=Expense)
def create_expense(expense: ExpenseCreate, db: Session = Depends(get_db)):
    try:
        return ExpenseService(db).create_expense(expense)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/expenses", response_model=ExpenseList)
def read_expenses(
    skip: int = 0,
    limit: int = 100,
    year: int | None = None,
    category_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    return ExpenseService(db).get_expenses(
        skip=skip,
        limit=limit,
        year=year,
        category_id=category_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/expenses/{expense_id}", response_model=Expense)
def read_expense(expense_id: int, db: Session = Depends(get_db)):
    expense = ExpenseService(db).get_expense(expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expense


@router.patch("/expenses/{expense_id}", response_model=Expense)
def update_expense(expense_id: int, expense: ExpenseUpdate, db: Session = Depends(get_db)):
    try:
        updated = ExpenseService(db).update_expense(expense_id, expense)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return updated


@router.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int, db: Session = Depends(get_db)):
    if not ExpenseService(db).delete_expense(expense_id):
        raise HTTPException(status_code=404, detail="Expense not found")
    return {"message": "Expense deleted"}
