import secrets
from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/group", tags=["Group Orders"])


GROUP_ORDERS: Dict[str, dict] = {}


class CreateGroupRequest(BaseModel):
    host_name: str = "Host"


class AddGroupItemRequest(BaseModel):
    member_name: str
    dish_name: str
    price: int
    quantity: int = 1


@router.post("/create")
def create_group_order(req: CreateGroupRequest):
    code = f"GRP-{secrets.token_hex(3).upper()}"
    GROUP_ORDERS[code] = {
        "code": code,
        "host": req.host_name.strip() or "Host",
        "items": [],
        "total_amount": 0,
    }
    return GROUP_ORDERS[code]


@router.get("/{code}")
def get_group_order(code: str):
    group = GROUP_ORDERS.get(code.upper())
    if not group:
        raise HTTPException(status_code=404, detail="Group order not found.")
    return group


@router.post("/{code}/items")
def add_group_item(code: str, req: AddGroupItemRequest):
    group = GROUP_ORDERS.get(code.upper())
    if not group:
        raise HTTPException(status_code=404, detail="Group order not found.")
    subtotal = req.price * max(1, req.quantity)
    group["items"].append({
        "member": req.member_name.strip() or "Friend",
        "name": req.dish_name.strip(),
        "price": req.price,
        "quantity": max(1, req.quantity),
        "subtotal": subtotal,
    })
    group["total_amount"] = sum(item["subtotal"] for item in group["items"])
    return group


@router.delete("/{code}/items/{index}")
def remove_group_item(code: str, index: int):
    group = GROUP_ORDERS.get(code.upper())
    if not group:
        raise HTTPException(status_code=404, detail="Group order not found.")
    if 0 <= index < len(group["items"]):
        group["items"].pop(index)
        group["total_amount"] = sum(item["subtotal"] for item in group["items"])
    return group
