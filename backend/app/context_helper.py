from datetime import datetime, timezone, timedelta
import urllib.request
import json

# Coordinates for Twiggy's 6 cities
CITY_COORDS = {
    "bengaluru": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
}

def _meal_period(hour: int) -> tuple[str, str]:
    if 6 <= hour < 11:
        return "morning", "breakfast items like idli, dosa, poha, or chai"
    if 11 <= hour < 16:
        return "afternoon", "filling lunch combos, thalis, bowls, or biryani"
    if 16 <= hour < 19:
        return "evening", "light snacks like pani puri, vada pav, samosa, or momos"
    if 19 <= hour < 23:
        return "night", "comforting dinner dishes, curries, rolls, or biryani"
    return "late night", "quick late-night bites, rolls, or easy snacks"

def _weather_hint(city: str) -> str:
    lat, lon = CITY_COORDS.get(city.lower().strip(), CITY_COORDS["bengaluru"])
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}&current=temperature_2m,weather_code&timezone=Asia/Kolkata"
    )
    try:
        with urllib.request.urlopen(url, timeout=2) as resp:
            data = json.loads(resp.read().decode())
            cur = data.get("current", {})
            temp = cur.get("temperature_2m")
            code = cur.get("weather_code", 0)
            if code >= 51:
                return f"rainy ({temp}°C) — suggest hot, crispy, or comforting warm dishes"
            if temp is not None and temp >= 32:
                return f"hot ({temp}°C) — suggest refreshing drinks, chaats, salads, or lighter meals"
            if temp is not None and temp <= 20:
                return f"cool ({temp}°C) — suggest warm soups, spicy dishes, or hot comfort food"
            return f"pleasant ({temp}°C)" if temp is not None else "unavailable"
    except Exception:
        return "unavailable"

def get_context_prompt(city: str = "Bengaluru") -> str:
    ist = timezone(timedelta(hours=5, minutes=30))
    now = datetime.now(ist)
    period, food_hint = _meal_period(now.hour)
    weather = _weather_hint(city)
    return (
        f"\nLIVE CONTEXT (use naturally only when user asks for suggestions or what to eat):\n"
        f"- Current time (IST): {now.strftime('%I:%M %p')} ({period}) — good for {food_hint}.\n"
        f"- Current weather in {city}: {weather}.\n"
        f"- Never override the user's diet, allergen, or budget guardrails for context suggestions.\n"
    )
