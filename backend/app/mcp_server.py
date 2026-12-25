from typing import Optional
from mcp.server.fastmcp import FastMCP
from app.database import SessionLocal
from app.models import User
from app import services

mcp = FastMCP("Twiggy Genie MCP Server")


def _get_user_by_token(db, token: str):
    if not token:
        return None
    clean = token.replace("Bearer ", "").strip()
    return db.query(User).filter(User.token == clean).first()


@mcp.tool()
def search_restaurants(
    token: str,
    cuisine: Optional[str] = None,
    city: Optional[str] = None,
    min_rating: Optional[float] = None,
    only_open: bool = True,
) -> dict:
    """Search open restaurants matching filters."""
    db = SessionLocal()
    try:
        user = _get_user_by_token(db, token)
        if not user:
            return {"error": "Unauthorized: invalid bearer token."}
        return {"restaurants": services.search_restaurants_service(db, user, cuisine, city, min_rating, only_open)}
    finally:
        db.close()


@mcp.tool()
def get_menu(
    token: str,
    restaurant_id: str,
    max_price: Optional[int] = None,
    min_spice: Optional[int] = None,
) -> dict:
    """Get the menu for a restaurant (e.g., R001)."""
    db = SessionLocal()
    try:
        user = _get_user_by_token(db, token)
        if not user:
            return {"error": "Unauthorized: invalid bearer token."}
        return services.get_menu_service(db, user, restaurant_id, max_price, min_spice)
    finally:
        db.close()


@mcp.tool()
def add_to_cart(token: str, dish_id: str, quantity: int = 1) -> dict:
    """Add a dish (e.g., D0001) to the user's cart with strict diet/allergen/open guardrails."""
    db = SessionLocal()
    try:
        user = _get_user_by_token(db, token)
        if not user:
            return {"error": "Unauthorized: invalid bearer token."}
        return services.add_to_cart_service(db, user, dish_id, quantity)
    finally:
        db.close()


@mcp.tool()
def view_cart(token: str) -> dict:
    """View all items currently in the user's cart."""
    db = SessionLocal()
    try:
        user = _get_user_by_token(db, token)
        if not user:
            return {"error": "Unauthorized: invalid bearer token."}
        return services.view_cart_service(db, user)
    finally:
        db.close()


@mcp.tool()
def preview_order(token: str) -> dict:
    """Preview the cart and generate a required, expiring confirmation_id for place_order."""
    db = SessionLocal()
    try:
        user = _get_user_by_token(db, token)
        if not user:
            return {"error": "Unauthorized: invalid bearer token."}
        return services.preview_order_service(db, user)
    finally:
        db.close()


@mcp.tool()
def place_order(token: str, confirmation_id: str, confirm_high_value: bool = False) -> dict:
    """Place an order using a valid confirmation_id returned by preview_order."""
    db = SessionLocal()
    try:
        user = _get_user_by_token(db, token)
        if not user:
            return {"error": "Unauthorized: invalid bearer token."}
        return services.place_order_service(db, user, confirmation_id, confirm_high_value)
    finally:
        db.close()


@mcp.tool()
def track_order(token: str, order_id: str) -> dict:
    """Track the live status of an order."""
    db = SessionLocal()
    try:
        user = _get_user_by_token(db, token)
        if not user:
            return {"error": "Unauthorized: invalid bearer token."}
        return services.track_order_service(db, user, order_id)
    finally:
        db.close()


@mcp.tool()
def cancel_order(token: str, order_id: str) -> dict:
    """Cancel an order if it is not yet out for delivery."""
    db = SessionLocal()
    try:
        user = _get_user_by_token(db, token)
        if not user:
            return {"error": "Unauthorized: invalid bearer token."}
        return services.cancel_order_service(db, user, order_id)
    finally:
        db.close()
