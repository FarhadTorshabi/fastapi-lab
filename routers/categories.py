from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from models import CategoryDB
from schemas import CategoryCreate, CategoryResponse

router = APIRouter(prefix="/categories", tags=["Categories"])

@router.post("/", response_model=CategoryResponse, status_code=201)
def create_category(category: CategoryCreate, db: Session = Depends(get_db)):
    db_category = CategoryDB(name=category.name)

    db.add(db_category)
    db.commit()
    db.refresh(db_category)

    return db_category

@router.get("/", response_model=list[CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    result = db.execute(select(CategoryDB))
    categories = result.scalars().all()

    return categories

@router.get("/{category_id}", response_model=CategoryResponse)
def get_category(category_id: int, db: Session = Depends(get_db)):
    result = db.execute(select(CategoryDB).where(CategoryDB.id == category_id))

    category = result.scalar_one_or_none()

    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")

    return category

@router.put("/{category_id}", response_model=CategoryResponse)
def update_category(category_id: int, category: CategoryCreate, db: Session = Depends(get_db)):

    result = db.execute(select(CategoryDB).where(CategoryDB.id == category_id))
    db_category = result.scalar_one_or_none()

    if db_category is None:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    db_category.name = category.name

    db.commit()
    db.refresh(db_category)
    
    return db_category

@router.delete("/{category_id}")
def delete_category(category_id: int, db: Session = Depends(get_db)):

    result = db.execute(select(CategoryDB).where(CategoryDB.id == category_id))
    db_category = result.scalar_one_or_none()

    if db_category is None:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    try:
        db.delete(db_category)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Cannot delete category because it has products."
        )

    return {"message": f"Category {category_id} deleted successfully."}