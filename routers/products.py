from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import CategoryDB, ProductDB
from schemas import Product, ProductDBResponse, ProductPatch
from exceptions import ProductNotFoundError
router = APIRouter()

@router.get("/db-products", response_model=list[ProductDBResponse])
def db_products(db: Session = Depends(get_db)):
    results = db.execute(select(ProductDB).options(joinedload(ProductDB.category)))
    products = results.scalars().all()

    return products

@router.get("/db-products/{product_id}", response_model=ProductDBResponse)
def get_db_product(product_id: int, db: Session = Depends(get_db)):
    result = db.execute(select(ProductDB).where(ProductDB.id == product_id))
    product = result.scalar_one_or_none()

    if product:
        return product
    
    raise ProductNotFoundError(product_id)

@router.post("/db-products", status_code=201, response_model=ProductDBResponse)
def create_db_product(product: Product, db: Session = Depends(get_db)):

    result = db.execute(
        select(CategoryDB).where(CategoryDB.id == product.category_id)
    )

    db_category = result.scalar_one_or_none()

    if db_category is None:
        raise HTTPException(
            status_code = 404,
            detail="Category not found"
        )

    db_product = ProductDB(
        name=product.name,
        price=product.price,
        category_id=product.category_id
    )
    db.add(db_product)
    db.commit()
    db.refresh(db_product)

    return db_product

@router.put("/db-products/{product_id}", response_model=ProductDBResponse)
def update_db_product(product_id: int, product: Product, db: Session = Depends(get_db)):

    result=db.execute(select(ProductDB).where(ProductDB.id == product_id))
    db_product = result.scalar_one_or_none()

    if not db_product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    result = db.execute(
        select(CategoryDB).where(CategoryDB.id == product.category_id)
    )

    db_category = result.scalar_one_or_none()

    if db_category is None:
        raise HTTPException(
            status_code=404,
            detail="Category not found"
        )

    db_product.name = product.name
    db_product.price = product.price
    db_product.category_id = product.category_id

    db.commit()
    db.refresh(db_product)
    
    return db_product

@router.delete("/db-products/{product_id}")
def delete_db_product(product_id: int, db: Session = Depends(get_db)):

    result = db.execute(select(ProductDB).where(ProductDB.id == product_id))
    db_product = result.scalar_one_or_none()

    if not db_product:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    db.delete(db_product)
    db.commit()

    return{
        "message": f"Product with product id {product_id} deleted successfully."
    }

@router.patch("/db-products/{product_id}", response_model=ProductDBResponse)
def patch_update_db_product(product_id: int, product: ProductPatch, db: Session = Depends(get_db)):

    result = db.execute(select(ProductDB).where(ProductDB.id == product_id))
    db_product = result.scalar_one_or_none()

    if db_product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    updates = product.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=422,
            detail="At least one field must be provided"
        )

    if any(value is None for value in updates.values()):
        raise HTTPException(
            status_code=422,
            detail="Fields cannot be null"
        )

    if "category_id" in updates:
        result = db.execute(
            select(CategoryDB).where(CategoryDB.id == updates["category_id"])
        )

        db_category = result.scalar_one_or_none()

        if db_category is None:
            raise HTTPException(
                status_code=404,
                detail="Category not found"
            )

    for field, value in updates.items():
        setattr(db_product, field, value)

    try:
        db.commit()
        db.refresh(db_product)
    except Exception:
        db.rollback()
        raise
    
    return db_product
