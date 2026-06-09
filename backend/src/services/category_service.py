from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.models.category import Category, CategoryCreate, CategoryList, CategoryUpdate, UNCATEGORIZED
from src.db.models import Expense as ExpenseModel
from src.repositories.category_repository import CategoryRepository


class CategoryService:
    def __init__(self, db: Session):
        self.db = db
        self.categories = CategoryRepository(db)

    def create_category(self, category: CategoryCreate, is_protected: bool = False) -> Category:
        try:
            db_category = self.categories.create(
                name=category.name.strip(),
                description=category.description,
                is_protected=is_protected,
            )
            self.db.commit()
            self.db.refresh(db_category)
            return Category.model_validate(db_category)
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("Category already exists") from exc

    def get_categories(
        self, skip: int = 0, limit: int = 100, include_protected: bool = True
    ) -> CategoryList:
        items = self.categories.list(
            skip=skip, limit=limit, include_protected=include_protected
        )
        total = self.categories.count(include_protected=include_protected)
        return CategoryList(items=[Category.model_validate(item) for item in items], total=total)

    def get_category(self, category_id: int) -> Category | None:
        category = self.categories.get(category_id)
        return Category.model_validate(category) if category else None

    def update_category(self, category_id: int, category: CategoryUpdate) -> Category | None:
        db_category = self.categories.get(category_id)
        if not db_category or db_category.is_protected:
            return None

        update_data = category.model_dump(exclude_unset=True)
        if "name" in update_data and update_data["name"] is not None:
            db_category.name = update_data["name"].strip()
        if "description" in update_data:
            db_category.description = update_data["description"]

        try:
            self.db.commit()
            self.db.refresh(db_category)
            return Category.model_validate(db_category)
        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError("Category already exists") from exc

    def delete_category(self, category_id: int) -> bool:
        category = self.categories.get(category_id)
        if not category or category.is_protected:
            return False

        uncategorized = self.ensure_uncategorized_exists_orm()
        self.db.query(ExpenseModel).filter(ExpenseModel.category_id == category.id).update(
            {ExpenseModel.category_id: uncategorized.id},
            synchronize_session=False,
        )

        self.categories.delete(category)
        self.db.commit()
        return True

    def get_category_by_name(self, name: str) -> Category | None:
        category = self.categories.get_by_name(name)
        return Category.model_validate(category) if category else None

    def ensure_uncategorized_exists_orm(self):
        uncategorized = self.categories.get_by_name(UNCATEGORIZED)
        if uncategorized:
            if not uncategorized.is_protected:
                uncategorized.is_protected = True
                self.db.commit()
                self.db.refresh(uncategorized)
            return uncategorized

        uncategorized = self.categories.create(
            name=UNCATEGORIZED,
            description="Default category for uncategorized expenses",
            is_protected=True,
        )
        self.db.commit()
        self.db.refresh(uncategorized)
        return uncategorized

    def ensure_uncategorized_exists(self) -> Category:
        return Category.model_validate(self.ensure_uncategorized_exists_orm())
