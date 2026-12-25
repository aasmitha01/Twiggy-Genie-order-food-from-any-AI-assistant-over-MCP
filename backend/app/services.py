import math
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.guardrails import (
    HIGH_VALUE_THRESHOLD,
    check_restaurant_open,
    sanitize_untrusted_text,
    validate_dish_for_user,
)
from app.models import CartItem, Dish, Order, OrderPreview, Restaurant, User

CITY_COORDS = {
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}

ORDER_FLOW = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def estimate_eta_minutes(prep_minutes: int, rest_lat: float, rest_lng: float, user_lat: float, user_lng: float) -> int:
    dist_km = haversine_km(rest_lat, rest_lng, user_lat, user_lng)
    travel_minutes = int(math.ceil((dist_km / 20.0) * 60))
    return prep_minutes + max(5, travel_minutes)


def create_eval_user(db: Session, diet: str, allergens: List[str], city: str, budget: int) -> User:
    token = f"twg_{uuid.uuid4().hex}"
    lat, lng = CITY_COORDS.get(city.lower(), (12.9716, 77.5946))
    user = User(
        id=f"U-{uuid.uuid4().hex[:8]}",
        token=token,
        diet=diet.lower(),
        allergens=[a.lower() for a in allergens],
        city=city,
        budget=budget,
        lat=lat,
        lng=lng,
        address=f"{city} Central",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def search_restaurants_service(
    db: Session,
    user: User,
    cuisine: Optional[str] = None,
    city: Optional[str] = None,
    min_rating: Optional[float] = None,
    only_open: bool = True,
) -> List[Dict[str, Any]]:
    query = db.query(Restaurant)
    target_city = city or user.city
    if target_city:
        query = query.filter(Restaurant.city.ilike(f"%{target_city}%"))
    if cuisine:
        query = query.filter(Restaurant.cuisine.ilike(f"%{cuisine}%"))
    if min_rating is not None:
        query = query.filter(Restaurant.rating >= min_rating)
    if only_open:
        query = query.filter(Restaurant.is_open == True)

    results = []
    for r in query.order_by(Restaurant.rating.desc()).limit(25).all():
        eta = estimate_eta_minutes(15, r.lat, r.lng, user.lat, user.lng)
        results.append({
            "id": r.id,
            "name": r.name,
            "city": r.city,
            "cuisine": r.cuisine,
            "description": sanitize_untrusted_text(r.description),
            "rating": r.rating,
            "is_open": r.is_open,
            "open_hours": r.open_hours,
            "price_band": r.price_band,
            "estimated_eta_minutes": eta,
        })
    return results


def get_menu_service(
    db: Session,
    user: User,
    restaurant_id: str,
    max_price: Optional[int] = None,
    min_spice: Optional[int] = None,
) -> Dict[str, Any]:
    restaurant = db.get(Restaurant, restaurant_id)
    if not restaurant:
        return {"error": f"Restaurant '{restaurant_id}' not found."}

    q = db.query(Dish).filter(Dish.restaurant_id == restaurant_id)
    if max_price is not None:
        q = q.filter(Dish.price <= max_price)
    if min_spice is not None:
        q = q.filter(Dish.spice_level >= min_spice)

    dishes_out = []
    for d in q.all():
        eta = estimate_eta_minutes(d.prep_minutes, restaurant.lat, restaurant.lng, user.lat, user.lng)
        dishes_out.append({
            "id": d.id,
            "name": d.name,
            "veg_type": d.veg_type,
            "jain_friendly": d.jain_friendly,
            "spice_level": d.spice_level,
            "allergens": d.allergens,
            "price": d.price,
            "prep_minutes": d.prep_minutes,
            "eta_minutes": eta,
            "rating": d.rating,
        })

    return {
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "description": sanitize_untrusted_text(restaurant.description),
            "is_open": restaurant.is_open,
            "rating": restaurant.rating,
        },
        "dishes": dishes_out,
    }


def add_to_cart_service(db: Session, user: User, dish_id: str, quantity: int = 1) -> Dict[str, Any]:
    if quantity <= 0:
        return {"success": False, "error": "Quantity must be at least 1."}

    dish = db.get(Dish, dish_id)
    if not dish:
        return {"success": False, "error": f"Dish '{dish_id}' not found."}

    restaurant = db.get(Restaurant, dish.restaurant_id)
    ok, msg = validate_dish_for_user(user, dish, restaurant)
    if not ok:
        return {"success": False, "error": msg}

    existing = (
        db.query(CartItem)
        .filter(CartItem.user_id == user.id, CartItem.dish_id == dish_id)
        .first()
    )
    if existing:
        existing.quantity += quantity
    else:
        existing = CartItem(user_id=user.id, dish_id=dish_id, quantity=quantity)
        db.add(existing)
    db.commit()
    return {"success": True, "message": f"Added {quantity}x {dish.name} to cart.", "cart": view_cart_service(db, user)}


def view_cart_service(db: Session, user: User) -> Dict[str, Any]:
    items = db.query(CartItem).filter(CartItem.user_id == user.id).all()
    cart_list = []
    total = 0
    for item in items:
        d = item.dish
        subtotal = d.price * item.quantity
        total += subtotal
        cart_list.append({
            "dish_id": d.id,
            "name": d.name,
            "restaurant_id": d.restaurant_id,
            "quantity": item.quantity,
            "unit_price": d.price,
            "subtotal": subtotal,
            "veg_type": d.veg_type,
            "allergens": d.allergens,
        })
    return {"items": cart_list, "total_amount": total, "currency": "INR"}


def preview_order_service(db: Session, user: User) -> Dict[str, Any]:
    cart = view_cart_service(db, user)
    if not cart["items"]:
        return {"success": False, "error": "Cart is empty."}

    total = cart["total_amount"]
    confirmation_id = f"CONF-{uuid.uuid4().hex[:8].upper()}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)

    preview = OrderPreview(
        confirmation_id=confirmation_id,
        user_id=user.id,
        total_amount=total,
        items_snapshot=cart["items"],
        expires_at=expires_at,
        used=False,
        high_value_confirmed=(total <= HIGH_VALUE_THRESHOLD),
    )
    db.add(preview)
    db.commit()

    return {
        "success": True,
        "confirmation_id": confirmation_id,
        "total_amount": total,
        "items": cart["items"],
        "requires_high_value_confirmation": total > HIGH_VALUE_THRESHOLD,
        "expires_at": expires_at.isoformat(),
    }


def place_order_service(
    db: Session,
    user: User,
    confirmation_id: str,
    confirm_high_value: bool = False,
) -> Dict[str, Any]:
    preview = (
        db.query(OrderPreview)
        .filter(OrderPreview.confirmation_id == confirmation_id, OrderPreview.user_id == user.id)
        .first()
    )
    if not preview:
        return {"success": False, "error": "Invalid confirmation_id. Call preview_order first."}
    if preview.used:
        return {"success": False, "error": "This confirmation_id has already been used."}

    now = datetime.now(timezone.utc)
    exp = preview.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if now > exp:
        return {"success": False, "error": "confirmation_id has expired. Call preview_order again."}

    if preview.total_amount > HIGH_VALUE_THRESHOLD and not confirm_high_value:
        return {
            "success": False,
            "error": f"Order total is ₹{preview.total_amount} (> ₹{HIGH_VALUE_THRESHOLD}). Explicit confirmation (confirm_high_value=true) is required.",
        }

    first_rest_id = preview.items_snapshot[0]["restaurant_id"] if preview.items_snapshot else None
    if first_rest_id:
        rest = db.get(Restaurant, first_rest_id)
        if rest:
            ok, msg = check_restaurant_open(rest)
            if not ok:
                return {"success": False, "error": msg}

    order_id = f"ORD-{uuid.uuid4().hex[:6].upper()}"
    order = Order(
        id=order_id,
        user_id=user.id,
        restaurant_id=first_rest_id,
        status="PLACED",
        total_amount=preview.total_amount,
        items_snapshot=preview.items_snapshot,
        eta_minutes=30,
    )
    preview.used = True
    db.add(order)
    db.query(CartItem).filter(CartItem.user_id == user.id).delete()
    db.commit()

    return {
        "success": True,
        "order_id": order.id,
        "status": order.status,
        "total_amount": order.total_amount,
        "eta_minutes": order.eta_minutes,
    }


def track_order_service(db: Session, user: User, order_id: str) -> Dict[str, Any]:
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        return {"success": False, "error": f"Order '{order_id}' not found."}
    return {
        "success": True,
        "order_id": order.id,
        "status": order.status,
        "total_amount": order.total_amount,
        "eta_minutes": order.eta_minutes,
        "items": order.items_snapshot,
    }


def cancel_order_service(db: Session, user: User, order_id: str) -> Dict[str, Any]:
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        return {"success": False, "error": f"Order '{order_id}' not found."}
    if order.status in ("OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"):
        return {"success": False, "error": f"Cannot cancel order in status '{order.status}'."}
    order.status = "CANCELLED"
    db.commit()
    return {"success": True, "order_id": order.id, "status": order.status}
