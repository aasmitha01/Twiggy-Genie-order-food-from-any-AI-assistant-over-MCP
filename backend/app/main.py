from contextlib import asynccontextmanager
from typing import List, Optional
from app.group_orders import router as group_router

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import services
from app.agent import run_genie_turn
from app.database import Base, engine, get_db
from app.mcp_server import mcp
from app.models import User

Base.metadata.create_all(bind=engine)
from app.database import SessionLocal
from app.models import Restaurant
from app.seed import seed_database

_db = SessionLocal()
try:
    if _db.query(Restaurant).count() == 0:
        seed_database()
finally:
    _db.close()


# Serve FastMCP cleanly at /mcp (instead of /mcp/mcp)
mcp.settings.streamable_http_path = "/"
mcp_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Twiggy Genie Commerce & MCP API",
    version="1.0.0",
    lifespan=lifespan,
    
)
app.include_router(group_router)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EvalTokenRequest(BaseModel):
    diet: str = "veg"
    allergens: List[str] = []
    city: str = "Bengaluru"
    budget: int = 500


class AddToCartRequest(BaseModel):
    dish_id: str
    quantity: int = 1


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirm_high_value: bool = False


class ChatRequest(BaseModel):
    message: str
    history: List[dict] = []


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Bearer token")
    token = authorization.replace("Bearer ", "").strip()
    user = db.query(User).filter(User.token == token).first()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user


@app.get("/")
def health():
    return {"status": "ok", "service": "Twiggy Genie API"}


@app.post("/api/eval/token")
def issue_eval_token(payload: EvalTokenRequest, db: Session = Depends(get_db)):
    user = services.create_eval_user(
        db=db,
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city,
        budget=payload.budget,
    )
    return {"token": user.token, "user_id": user.id}


@app.get("/api/restaurants")
def list_restaurants(
    cuisine: Optional[str] = None,
    city: Optional[str] = None,
    min_rating: Optional[float] = None,
    only_open: bool = True,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"restaurants": services.search_restaurants_service(db, user, cuisine, city, min_rating, only_open)}


@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    max_price: Optional[int] = None,
    min_spice: Optional[int] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return services.get_menu_service(db, user, restaurant_id, max_price, min_spice)


@app.post("/api/cart")
def add_to_cart(
    payload: AddToCartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return services.add_to_cart_service(db, user, payload.dish_id, payload.quantity)


@app.get("/api/cart")
def view_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return services.view_cart_service(db, user)


@app.post("/api/orders/preview")
def preview_order(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return services.preview_order_service(db, user)


@app.post("/api/orders")
def place_order(
    payload: PlaceOrderRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return services.place_order_service(db, user, payload.confirmation_id, payload.confirm_high_value)


@app.get("/api/orders/{order_id}")
def track_order(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return services.track_order_service(db, user, order_id)


@app.post("/api/orders/{order_id}/cancel")
def cancel_order(order_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return services.cancel_order_service(db, user, order_id)


@app.post("/api/chat")
def chat_with_genie(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return run_genie_turn(db=db, user=user, message=payload.message, history=payload.history)


# Mount FastMCP Streamable HTTP app at /mcp
app.mount("/mcp", mcp_app)
