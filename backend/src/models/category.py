from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


UNCATEGORIZED = "Uncategorized"


class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1)
    description: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1)
    description: Optional[str] = None


class Category(CategoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_protected: bool = False


class CategorySummary(BaseModel):
    id: int
    name: str


class CategoryList(BaseModel):
    items: list[Category]
    total: int
