import json
from pathlib import Path
from app.database import Base, SessionLocal, engine
from app.models import Dish, Restaurant

DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "twiggy_genie_v1"


def seed_database():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        restaurants_path = DATA_DIR / "restaurants.json"
        if not restaurants_path.exists():
            print(f"ERROR: Could not find {restaurants_path}")
            print("Please copy your extracted 'twiggy_genie_v1' folder into twiggy-genie/data/")
            return

        with open(restaurants_path, "r", encoding="utf-8") as f:
            restaurants = json.load(f)

        added_r = 0
        for r in restaurants:
            if not db.get(Restaurant, r["id"]):
                db.add(Restaurant(
                    id=r["id"],
                    name=r["name"],
                    city=r["city"],
                    cuisine=r["cuisine"],
                    description=r.get("description", ""),
                    lat=float(r["lat"]),
                    lng=float(r["lng"]),
                    rating=float(r.get("rating", 4.0)),
                    open_hours=r.get("open_hours", "10:00-23:00"),
                    is_open=bool(r.get("is_open", True)),
                    price_band=int(r.get("price_band", 2)),
                ))
                added_r += 1
        db.commit()

        dishes_path = DATA_DIR / "dishes.json"
        with open(dishes_path, "r", encoding="utf-8") as f:
            dishes = json.load(f)

        added_d = 0
        for d in dishes:
            if not db.get(Dish, d["id"]):
                db.add(Dish(
                    id=d["id"],
                    restaurant_id=d["restaurant_id"],
                    name=d["name"],
                    veg_type=d["veg_type"],
                    jain_friendly=bool(d.get("jain_friendly", False)),
                    spice_level=int(d.get("spice_level", 2)),
                    allergens=d.get("allergens", []),
                    price=int(d["price"]),
                    prep_minutes=int(d.get("prep_minutes", 15)),
                    rating=float(d.get("rating", 4.0)),
                ))
                added_d += 1
        db.commit()

        print(f"Seed complete! Added {added_r} restaurants and {added_d} dishes.")
        print(f"Total in DB: {db.query(Restaurant).count()} restaurants, {db.query(Dish).count()} dishes.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
