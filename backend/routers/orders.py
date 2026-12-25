import json
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.main import Order, OrderInput, Product, User, current_user, db_session, optional_user, require_seller

router = APIRouter()

@router.post("/api/orders", status_code=status.HTTP_201_CREATED)
def create_order(data: OrderInput, user: Optional[User] = Depends(optional_user), db: Session = Depends(db_session)):
    quantities = {}
    for line in data.items:
        quantities[line.product_id] = quantities.get(line.product_id, 0) + line.quantity
    products = {}
    for product_id, quantity in quantities.items():
        product = db.scalar(select(Product).where(Product.id == product_id).with_for_update())
        if not product or not product.active: raise HTTPException(404, "A product in your basket is no longer available.")
        if product.stock < quantity: raise HTTPException(409, f"Only {product.stock} of {product.name} are currently available.")
        products[product_id] = product
    by_seller = {}
    for product_id, quantity in quantities.items():
        product = products[product_id]
        product.stock -= quantity
        by_seller.setdefault(product.seller_id, []).append({"product_id": product.id, "seller_id": product.seller_id, "name": product.name, "quantity": quantity, "unit_price_paise": product.price_paise, "image_url": product.image_url})
    created = []
    try:
        for seller_id, items in by_seller.items():
            total = sum(item["unit_price_paise"] * item["quantity"] for item in items)
            order = Order(user_id=user.id if user else None, buyer_email=(data.email.lower().strip() if data.email else (user.email if user else None)), items_json=json.dumps(items), total_paise=total, customer_name=data.customer_name.strip(), phone=data.phone.strip(), address=data.address.strip(), payment_method="cod", status="placed_cod")
            db.add(order); db.flush()
            created.append({"id": order.id, "seller_id": seller_id, "status": order.status, "payment_method": order.payment_method, "currency": order.currency, "total_paise": order.total_paise})
        db.commit()
    except Exception:
        db.rollback()
        raise
    return {"orders": created, "payment_method": "cod", "message": "Order placed with cash on delivery. Each seller receives a separate order."}
@router.get("/api/orders/mine")
def list_orders(user: User = Depends(current_user), db: Session = Depends(db_session)):
    rows = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc())).all()
    return [{"id": row.id, "status": row.status, "currency": row.currency, "total_paise": row.total_paise, "items": json.loads(row.items_json), "date": row.created_at.date().isoformat()} for row in rows]


@router.get("/api/seller/orders")
def seller_orders(user: User = Depends(require_seller), db: Session = Depends(db_session)):
    result = []
    rows = db.scalars(select(Order).order_by(Order.created_at.desc())).all()
    for order in rows:
        items = [item for item in json.loads(order.items_json) if item.get("seller_id") == user.id]
        if items:
            result.append({"id": order.id, "status": order.status, "payment_method": order.payment_method, "customer_name": order.customer_name, "buyer_email": order.buyer_email, "phone": order.phone, "address": order.address, "items": items, "total_paise": sum(item["unit_price_paise"] * item["quantity"] for item in items), "date": order.created_at.date().isoformat()})
    return result

@router.patch("/api/seller/orders/{order_id}")
def update_seller_order(order_id: int, new_status: Literal["confirmed", "packed", "shipped", "delivered", "cancelled"], user: User = Depends(require_seller), db: Session = Depends(db_session)):
    order = db.get(Order, order_id)
    if not order: raise HTTPException(404, "Order not found.")
    items = json.loads(order.items_json)
    if not any(item.get("seller_id") == user.id for item in items): raise HTTPException(404, "Order not found.")
    if order.status in ("cancelled", "delivered") and new_status != order.status: raise HTTPException(409, "This order is already closed.")
    if new_status == "cancelled" and order.status == "shipped": raise HTTPException(409, "A shipped order cannot be cancelled here.")
    if new_status == "cancelled" and order.status != "cancelled":
        for item in items:
            product = db.get(Product, item["product_id"])
            if product: product.stock += item["quantity"]
    order.status = new_status; db.commit()
    return {"id": order.id, "status": order.status}
