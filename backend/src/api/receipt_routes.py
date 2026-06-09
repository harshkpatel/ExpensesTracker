from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.expense import Expense
from src.models.receipt import Receipt, ReceiptExpenseCreate, ReceiptParseResponse
from src.services.receipt_service import ReceiptService

router = APIRouter()


@router.post("/receipts/parse", response_model=ReceiptParseResponse)
async def parse_receipt(file: UploadFile = File(...), db: Session = Depends(get_db)):
    try:
        return await ReceiptService(db).parse_receipt(file)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/receipts/{receipt_id}", response_model=Receipt)
def get_receipt(receipt_id: int, db: Session = Depends(get_db)):
    receipt = ReceiptService(db).get_receipt(receipt_id)
    if receipt is None:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return receipt


@router.post("/receipts/{receipt_id}/expense", response_model=Expense)
def create_expense_from_receipt(
    receipt_id: int, draft: ReceiptExpenseCreate, db: Session = Depends(get_db)
):
    expense = ReceiptService(db).create_expense_from_receipt(receipt_id, draft)
    if expense is None:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return expense
