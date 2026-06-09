from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.category import Category, CategoryCreate, CategoryList, CategoryUpdate
from src.services.category_service import CategoryService

router = APIRouter()


@router.post("/categories", response_model=Category)
def create_category(category: CategoryCreate, db: Session = Depends(get_db)):
    try:
        return CategoryService(db).create_category(category)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/categories", response_model=CategoryList)
def read_categories(
    skip: int = 0,
    limit: int = 100,
    include_protected: bool = Query(True),
    db: Session = Depends(get_db),
):
    return CategoryService(db).get_categories(
        skip=skip, limit=limit, include_protected=include_protected
    )


@router.get("/categories/{category_id}", response_model=Category)
def read_category(category_id: int, db: Session = Depends(get_db)):
    category = CategoryService(db).get_category(category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


@router.patch("/categories/{category_id}", response_model=Category)
def update_category(
    category_id: int, category: CategoryUpdate, db: Session = Depends(get_db)
):
    try:
        updated = CategoryService(db).update_category(category_id, category)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=404, detail="Category not found or protected")
    return updated


@router.delete("/categories/{category_id}")
def delete_category(category_id: int, db: Session = Depends(get_db)):
    if not CategoryService(db).delete_category(category_id):
        raise HTTPException(status_code=404, detail="Category not found or protected")
    return {"message": "Category deleted", "moved_expenses_to_category_id": 1}
