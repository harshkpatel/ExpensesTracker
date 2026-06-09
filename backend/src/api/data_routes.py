from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from src.db.database import get_db
from src.db.models import Category, Expense, Receipt
from src.models.category import CategoryCreate
from src.models.expense import ExpenseCreate
from src.services.category_service import CategoryService
from src.services.expense_service import ExpenseService
from src.utils.money import cents_to_amount

router = APIRouter()


@router.get("/export")
def export_data(db: Session = Depends(get_db)):
    categories = db.query(Category).order_by(Category.id.asc()).all()
    expenses = (
        db.query(Expense)
        .options(joinedload(Expense.category))
        .order_by(Expense.id.asc())
        .all()
    )
    receipts = db.query(Receipt).order_by(Receipt.id.asc()).all()

    return {
        "version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "categories": [
            {
                "id": category.id,
                "name": category.name,
                "description": category.description,
                "is_protected": category.is_protected,
            }
            for category in categories
        ],
        "expenses": [
            {
                "id": expense.id,
                "amount": cents_to_amount(expense.amount_cents),
                "currency": expense.currency,
                "description": expense.description,
                "date": expense.date.isoformat(),
                "category_id": expense.category_id,
                "receipt_id": expense.receipt_id,
            }
            for expense in expenses
        ],
        "receipts": [
            {
                "id": receipt.id,
                "merchant_name": receipt.merchant_name,
                "store_key": receipt.store_key,
                "parser_name": receipt.parser_name,
                "parse_status": receipt.parse_status,
            }
            for receipt in receipts
        ],
    }


@router.post("/import")
def import_data(payload: dict, db: Session = Depends(get_db)):
    if payload.get("version") != 1:
        raise HTTPException(status_code=400, detail="Unsupported import version")

    db.query(Expense).delete()
    db.query(Category).filter(Category.is_protected.is_(False)).delete()
    db.commit()

    category_service = CategoryService(db)
    category_service.ensure_uncategorized_exists()
    category_id_map = {}
    for category in payload.get("categories", []):
        if category.get("is_protected"):
            continue
        created = category_service.create_category(
            CategoryCreate(name=category["name"], description=category.get("description"))
        )
        category_id_map[category.get("id")] = created.id

    expense_service = ExpenseService(db)
    for expense in payload.get("expenses", []):
        expense_service.create_expense(
            ExpenseCreate(
                amount=expense["amount"],
                currency=expense.get("currency", "CAD"),
                description=expense.get("description"),
                date=expense["date"],
                category_id=category_id_map.get(expense.get("category_id")),
            )
        )

    return {"message": "Data imported"}
