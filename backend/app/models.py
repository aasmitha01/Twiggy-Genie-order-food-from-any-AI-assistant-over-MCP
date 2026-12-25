from datetime import datetime, timezone
from sqlalchemy import (
    Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text
)
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=True, index=True)
    password_hash = Column(String, nullable=True)
    token = Column(String, unique=True, nullable=False, index=True)
    diet = Column(String, default="veg")  # veg | jain | eggetarian | nonveg
    allergens = Column(JSON, default=list)  # e.g. ["peanut", "dairy"]
    city = Column(String, default="Bengaluru")
    budget = Column(Integer, default=500)
    address = Column(String, default="Default City Center")
    lat = Column(Float, default=12.9716)
    lng = Column(Float, default=77.5946)
    created_at = Column(DateTime, default=utcnow)


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String, primary_key=True, index=True)  # R001..R120
    name = Column(String, nullable=False, index=True)
    city = Column(String, nullable=False, index=True)
    cuisine = Column(String, nullable=False, index=True)
    description = Column(Text, default="")
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    rating = Column(Float, default=4.0)
    open_hours = Column(String, default="10:00-23:00")
    is_open = Column(Boolean, default=True, index=True)
    price_band = Column(Integer, default=2)

    dishes = relationship("Dish", back_populates="restaurant")


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String, primary_key=True, index=True)  # D0001..D3000
    restaurant_id = Column(String, ForeignKey("restaurants.id"), nullable=False, index=True)
    name = Column(String, nullable=False, index=True)
    veg_type = Column(String, nullable=False, index=True)  # veg | egg | nonveg
    jain_friendly = Column(Boolean, default=False)
    spice_level = Column(Integer, default=2)  # 1..5
    allergens = Column(JSON, default=list)
    price = Column(Integer, nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float, default=4.0)

    restaurant = relationship("Restaurant", back_populates="dishes")


class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    dish_id = Column(String, ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, default=1, nullable=False)

    dish = relationship("Dish")


class OrderPreview(Base):
    __tablename__ = "order_previews"

    confirmation_id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    total_amount = Column(Integer, nullable=False)
    items_snapshot = Column(JSON, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False)
    high_value_confirmed = Column(Boolean, default=False)


class Order(Base):
    __tablename__ = "orders"

    id = Column(String, primary_key=True, index=True)  # ORD-xxxx
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    restaurant_id = Column(String, ForeignKey("restaurants.id"), nullable=True)
    status = Column(String, default="PLACED")  # PLACED->ACCEPTED->PREPARING->OUT_FOR_DELIVERY->DELIVERED | CANCELLED
    total_amount = Column(Integer, nullable=False)
    items_snapshot = Column(JSON, nullable=False)
    eta_minutes = Column(Integer, default=30)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
