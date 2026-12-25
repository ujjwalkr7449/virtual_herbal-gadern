import json
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.main import Product, User, db_session, product_json, require_seller, save_product_images

router = APIRouter()

@router.get("/api/products")
def browse_products(q: Optional[str] = None, category: Optional[str] = None, db: Session = Depends(db_session)):
    query = select(Product).where(Product.active.is_(True))
    if q and q.strip(): query = query.where(Product.name.ilike(f"%{q.strip()}%"))
    if category and category.strip(): query = query.where(Product.category.ilike(category.strip()))
    products = db.scalars(query.order_by(Product.created_at.desc())).all()
    return [dict(product_json(p), seller_name=(seller.first_name + " " + seller.last_name)) for p in products if (seller := db.get(User, p.seller_id)) is not None]

@router.get("/api/seller/products")
def seller_products(user: User = Depends(require_seller), db: Session = Depends(db_session)):
    rows = db.scalars(select(Product).where(Product.seller_id == user.id).order_by(Product.created_at.desc())).all()
    return [dict(product_json(p), seller_name=(user.first_name + " " + user.last_name)) for p in rows]

@router.post("/api/seller/products", status_code=status.HTTP_201_CREATED)
async def create_product(name: str = Form(min_length=2, max_length=140), description: str = Form(min_length=10, max_length=5000), category: str = Form(min_length=2, max_length=80), price: float = Form(gt=0, le=10000000), stock: int = Form(ge=0, le=100000), images: list[UploadFile] = File(...), user: User = Depends(require_seller), db: Session = Depends(db_session)):
    if round(price * 100) < 1: raise HTTPException(422, "Price must be at least ₹0.01.")
    image_urls = await save_product_images(images)
    product = Product(seller_id=user.id, name=name.strip(), description=description.strip(), category=category.strip(), price_paise=round(price * 100), stock=stock, image_url=image_urls[0], images_json=json.dumps(image_urls))
    db.add(product); db.commit(); db.refresh(product)
    return dict(product_json(product), seller_name=(user.first_name + " " + user.last_name))

@router.put("/api/seller/products/{product_id}")
async def update_product(product_id: int, name: str = Form(min_length=2, max_length=140), description: str = Form(min_length=10, max_length=5000), category: str = Form(min_length=2, max_length=80), price: float = Form(gt=0, le=10000000), stock: int = Form(ge=0, le=100000), images: Optional[list[UploadFile]] = File(None), user: User = Depends(require_seller), db: Session = Depends(db_session)):
    product = db.scalar(select(Product).where(Product.id == product_id, Product.seller_id == user.id))
    if not product: raise HTTPException(404, "Listing not found.")
    product.name=name.strip(); product.description=description.strip(); product.category=category.strip(); product.price_paise=round(price * 100); product.stock=stock
    if images and any(image.filename for image in images):
        image_urls = await save_product_images(images)
        product.image_url = image_urls[0]
        product.images_json = json.dumps(image_urls)
    db.commit(); db.refresh(product)
    return dict(product_json(product), seller_name=(user.first_name + " " + user.last_name))

@router.delete("/api/seller/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_product(product_id: int, user: User = Depends(require_seller), db: Session = Depends(db_session)):
    product = db.scalar(select(Product).where(Product.id == product_id, Product.seller_id == user.id))
    if not product: raise HTTPException(404, "Listing not found.")
    product.active = False; db.commit()

@router.patch("/api/seller/products/{product_id}/visibility")
def seller_product_visibility(product_id: int, active: bool, user: User = Depends(require_seller), db: Session = Depends(db_session)):
    product = db.scalar(select(Product).where(Product.id == product_id, Product.seller_id == user.id))
    if not product: raise HTTPException(404, "Listing not found.")
    product.active = active
    db.commit()
    return {"id": product.id, "active": product.active}
