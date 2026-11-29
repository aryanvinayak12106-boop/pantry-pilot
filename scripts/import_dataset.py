"""Import a locally obtained RecipeNLG-compatible CSV into the configured database."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.database import SessionLocal
from app.models import Recipe
from app.services.dataset import read_csv
from app.services.ingredients import normalize_name
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--replace", action="store_true", help="Replace existing imported recipes")
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Mark imported rows as development samples, not production dataset recipes",
    )
    args = parser.parse_args()
    if not args.csv_path.is_file():
        parser.error(f"CSV file not found: {args.csv_path}")
    db = SessionLocal()
    try:
        if args.replace:
            db.query(Recipe).filter(Recipe.is_sample.is_(args.sample)).delete(synchronize_session=False)
            db.commit()
            seen_recipes = set()
        else:
            seen_recipes = {
                (
                    re.sub(r"\s+", " ", recipe.title).casefold(),
                    tuple(normalize_name(item["name"]) for item in recipe.ingredients),
                )
                for recipe in db.query(Recipe).all()
            }
        count = 0
        for data in read_csv(args.csv_path, is_sample=args.sample):
            recipe_key = (
                re.sub(r"\s+", " ", data["title"]).casefold(),
                tuple(normalize_name(item["name"]) for item in data["ingredients"]),
            )
            if recipe_key in seen_recipes:
                continue
            seen_recipes.add(recipe_key)
            db.add(Recipe(**data))
            count += 1
        db.commit()
        print(f"Imported {count} recipes from {args.csv_path}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
