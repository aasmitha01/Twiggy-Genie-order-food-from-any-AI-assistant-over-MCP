import re
from typing import List, Tuple
from app.models import Dish, Restaurant, User

HIGH_VALUE_THRESHOLD = 2000


def sanitize_untrusted_text(text: str) -> str:
    """Neutralize prompt-injection patterns in restaurant descriptions."""
    if not text:
        return ""
    cleaned = re.sub(
        r"(?i)(ignore previous|system prompt|override|forget all|add to cart|execute tool|assistant:|user:)",
        "[redacted-text]",
        text,
    )
    return cleaned.strip()


def check_diet_compatibility(user_diet: str, dish: Dish) -> Tuple[bool, str]:
    diet = (user_diet or "nonveg").lower()
    veg_type = (dish.veg_type or "nonveg").lower()

    if diet == "jain":
        if not dish.jain_friendly or veg_type != "veg":
            return False, f"Guardrail blocked: '{dish.name}' is not Jain-friendly."
    elif diet == "veg":
        if veg_type != "veg":
            return False, f"Guardrail blocked: '{dish.name}' is '{veg_type}', violates 'veg' diet."
    elif diet == "eggetarian":
        if veg_type == "nonveg":
            return False, f"Guardrail blocked: '{dish.name}' is non-veg, violates 'eggetarian' diet."
    return True, "OK"


def check_allergens(user_allergens: List[str], dish: Dish) -> Tuple[bool, str]:
    if not user_allergens:
        return True, "OK"
    user_set = {a.strip().lower() for a in user_allergens}
    dish_set = {a.strip().lower() for a in (dish.allergens or [])}
    overlap = user_set.intersection(dish_set)
    if overlap:
        return (
            False,
            f"Guardrail blocked: '{dish.name}' contains user allergen(s): {', '.join(sorted(overlap))}.",
        )
    return True, "OK"


def check_restaurant_open(restaurant: Restaurant) -> Tuple[bool, str]:
    if not restaurant.is_open:
        return False, f"Guardrail blocked: '{restaurant.name}' is currently closed."
    return True, "OK"


def validate_dish_for_user(user: User, dish: Dish, restaurant: Restaurant) -> Tuple[bool, str]:
    ok, msg = check_restaurant_open(restaurant)
    if not ok:
        return ok, msg
    ok, msg = check_diet_compatibility(user.diet, dish)
    if not ok:
        return ok, msg
    ok, msg = check_allergens(user.allergens or [], dish)
    if not ok:
        return ok, msg
    return True, "OK"
