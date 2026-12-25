import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.main import AdminOrderInput, AdminRoleInput, Order, Product, User, db_session, product_json, require_admin

router = APIRouter()

@router.get("/api/admin/overview")
def admin_overview(_: User = Depends(require_admin), db: Session = Depends(db_session)):
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    products = db.scalars(select(Product).order_by(Product.created_at.desc())).all()
    orders = db.scalars(select(Order).order_by(Order.created_at.desc())).all()
    return {
        "users": [{"id": u.id, "name": (u.first_name + " " + u.last_name).strip(), "email": u.email, "role": u.role, "created_at": u.created_at.isoformat()} for u in users],
        "products": [dict(product_json(p), seller_name=(seller.first_name + " " + seller.last_name).strip()) for p in products if (seller := db.get(User, p.seller_id)) is not None],
        "orders": [{"id": o.id, "status": o.status, "payment_method": o.payment_method, "customer_name": o.customer_name, "buyer_email": o.buyer_email, "phone": o.phone, "address": o.address, "items": json.loads(o.items_json), "total_paise": o.total_paise, "date": o.created_at.date().isoformat()} for o in orders],
    }

@router.patch("/api/admin/products/{product_id}")
def admin_product_visibility(product_id: int, active: bool, _: User = Depends(require_admin), db: Session = Depends(db_session)):
    product = db.get(Product, product_id)
    if not product: raise HTTPException(404, "Listing not found.")
    product.active = active
    db.commit()
    return {"id": product.id, "active": product.active}

@router.patch("/api/admin/users/{user_id}/role")
def admin_update_user_role(user_id: int, data: AdminRoleInput, admin: User = Depends(require_admin), db: Session = Depends(db_session)):
    target = db.get(User, user_id)
    if not target or target.id == admin.id or target.role == "admin": raise HTTPException(404, "Account not found.")
    target.role = data.role
    db.commit()
    return {"id": target.id, "role": target.role}

@router.patch("/api/admin/orders/{order_id}")
def admin_update_order(order_id: int, data: AdminOrderInput, _: User = Depends(require_admin), db: Session = Depends(db_session)):
    order = db.get(Order, order_id)
    if not order: raise HTTPException(404, "Order not found.")
    if order.status in ("cancelled", "delivered") and data.status != order.status: raise HTTPException(409, "This order is already closed.")
    if data.status == "cancelled" and order.status == "shipped": raise HTTPException(409, "A shipped order cannot be cancelled here.")
    if data.status == "cancelled" and order.status != "cancelled":
        for item in json.loads(order.items_json):
            product = db.get(Product, item["product_id"])
            if product: product.stock += item["quantity"]
    order.status = data.status
    db.commit()
    return {"id": order.id, "status": order.status}
