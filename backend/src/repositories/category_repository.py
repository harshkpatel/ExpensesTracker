from sqlalchemy.orm import Session

from src.db.models import Category


class CategoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, name: str, description: str | None = None, is_protected: bool = False) -> Category:
        category = Category(name=name, description=description, is_protected=is_protected)
        self.db.add(category)
        self.db.flush()
        return category

    def get(self, category_id: int) -> Category | None:
        return self.db.query(Category).filter(Category.id == category_id).first()

    def get_by_name(self, name: str) -> Category | None:
        return self.db.query(Category).filter(Category.name == name).first()

    def list(self, skip: int = 0, limit: int = 100, include_protected: bool = True) -> list[Category]:
        query = self.db.query(Category)
        if not include_protected:
            query = query.filter(Category.is_protected.is_(False))
        return query.order_by(Category.name.asc()).offset(skip).limit(limit).all()

    def count(self, include_protected: bool = True) -> int:
        query = self.db.query(Category)
        if not include_protected:
            query = query.filter(Category.is_protected.is_(False))
        return query.count()

    def delete(self, category: Category) -> None:
        self.db.delete(category)
