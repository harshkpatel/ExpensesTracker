from datetime import date as Date
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class ReceiptItemDraft(BaseModel):
    name: str
    quantity: Optional[str] = None
    amount: Optional[float] = None
    raw_text: Optional[str] = None


class ReceiptExpenseDraft(BaseModel):
    amount: float = 0
    currency: str = "CAD"
    description: str = "Receipt expense"
    date: Date = Field(default_factory=Date.today)
    category_id: Optional[int] = None


class ParsedReceiptDraft(BaseModel):
    merchant_name: Optional[str] = None
    store_key: str = "unknown"
    parser_name: str = "FallbackReceiptParser"
    confidence: float = 0
    draft_expense: ReceiptExpenseDraft
    items: list[ReceiptItemDraft] = []
    warnings: list[str] = []
    ocr_text: str = ""


class ReceiptParseResponse(BaseModel):
    receipt_id: int
    merchant_name: Optional[str] = None
    store_key: str
    parser_name: str
    confidence: float
    draft_expense: ReceiptExpenseDraft
    items: list[ReceiptItemDraft]
    warnings: list[str]


class Receipt(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    merchant_name: Optional[str] = None
    store_key: Optional[str] = None
    image_path: str
    parser_name: Optional[str] = None
    parse_status: str
    parsed_payload: Optional[dict[str, Any]] = None


class ReceiptExpenseCreate(ReceiptExpenseDraft):
    pass
