from datetime import date as Date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from src.models.category import CategorySummary


class ExpenseBase(BaseModel):
    amount: float = Field(..., gt=0)
    currency: str = Field(default="CAD", min_length=3, max_length=3)
    description: Optional[str] = None
    date: Date = Field(default_factory=Date.today)
    category_id: Optional[int] = None
    receipt_id: Optional[int] = None


class ExpenseCreate(ExpenseBase):
    pass


class ExpenseUpdate(BaseModel):
    amount: Optional[float] = Field(None, gt=0)
    currency: Optional[str] = Field(None, min_length=3, max_length=3)
    description: Optional[str] = None
    date: Optional[Date] = None
    category_id: Optional[int] = None
    receipt_id: Optional[int] = None


class Expense(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: float
    currency: str
    description: Optional[str] = None
    date: Date
    category: Optional[CategorySummary] = None
    category_id: int
    receipt_id: Optional[int] = None


class ExpenseList(BaseModel):
    items: list[Expense]
    total: int
