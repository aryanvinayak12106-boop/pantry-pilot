import csv
import io
from datetime import date, timedelta

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Favorite, PantryItem, Recipe, RecipeHistory, ShoppingItem, ShoppingList
from app.schemas import GeneratedRecipe, GenerateRequest, PantryCreate, PantryOut, RecipeOut, ShoppingItemCreate, ShoppingListOut
from app.services.ai import AIUnavailable, generate_recipe
from app.services.ingredients import aggregate_ingredients, normalize_name, pantry_match

app = FastAPI(title="PantryPilot API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok", "database": "connected"}


@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    today = date.today()
    expiring = db.scalar(select(func.count()).select_from(PantryItem).where(
        PantryItem.expires_on.is_not(None), PantryItem.expires_on <= today + timedelta(days=3)
    ))
    return {
        "recipe_count": db.scalar(select(func.count()).select_from(Recipe)) or 0,
        "pantry_item_count": db.scalar(select(func.count()).select_from(PantryItem)) or 0,
        "favorite_count": db.scalar(select(func.count()).select_from(Favorite)) or 0,
        "expiring_soon_count": expiring or 0,
        "dataset_available": bool(db.scalar(select(func.count()).select_from(Recipe))),
    }


@app.get("/api/recipes", response_model=list[RecipeOut])
def recipes(
    q: str = "", cuisine: str | None = None, limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0), pantry_rank: bool = False, db: Session = Depends(get_db),
):
    query = select(Recipe)
    if q.strip():
        search_term = f"%{q.strip()}%"
        query = query.where(or_(
            Recipe.title.ilike(search_term),
            cast(Recipe.ingredients, String).ilike(search_term),
        ))
    if cuisine:
        query = query.where(Recipe.cuisine.ilike(cuisine))
    rows = list(db.scalars(query.order_by(Recipe.title).offset(offset).limit(limit * 4 if pantry_rank else limit)))
    if pantry_rank:
        pantry = [{"name": p.name, "quantity": p.quantity, "unit": p.unit} for p in db.scalars(select(PantryItem))]
        rows.sort(key=lambda r: (
            -sum(bool(x["available"]) for x in pantry_match(r.ingredients or [], [dict(p) for p in pantry])),
            r.title.lower(),
        ))
        rows = rows[:limit]
    return rows


@app.get("/api/recipes/{recipe_id}", response_model=RecipeOut)
def recipe_detail(recipe_id: int, db: Session = Depends(get_db)):
    row = db.get(Recipe, recipe_id)
    if not row:
        raise HTTPException(404, "Recipe not found")
    db.add(RecipeHistory(recipe_id=recipe_id))
    db.commit()
    return row


@app.get("/api/recipes/{recipe_id}/scale")
def scale_recipe(recipe_id: int, servings: int = Query(ge=1, le=100), db: Session = Depends(get_db)):
    row = db.get(Recipe, recipe_id)
    if not row:
        raise HTTPException(404, "Recipe not found")
    factor = servings / max(1, row.servings)
    return {"recipe_id": row.id, "servings": servings, "ingredients": [
        {**ingredient, "quantity": round(ingredient["quantity"] * factor, 3) if ingredient.get("quantity") is not None else None}
        for ingredient in row.ingredients
    ]}


@app.get("/api/recipes/{recipe_id}/pantry-match")
def match_recipe(recipe_id: int, db: Session = Depends(get_db)):
    row = db.get(Recipe, recipe_id)
    if not row:
        raise HTTPException(404, "Recipe not found")
    pantry = [{"name": x.name, "quantity": x.quantity, "unit": x.unit} for x in db.scalars(select(PantryItem))]
    return {"recipe_id": row.id, "ingredients": pantry_match(row.ingredients or [], pantry)}


@app.get("/api/pantry", response_model=list[PantryOut])
def get_pantry(q: str = "", db: Session = Depends(get_db)):
    query = select(PantryItem).order_by(PantryItem.name)
    if q:
        query = query.where(PantryItem.name.ilike(f"%{q}%"))
    return db.scalars(query).all()


@app.post("/api/pantry", response_model=PantryOut, status_code=201)
def add_pantry(payload: PantryCreate, db: Session = Depends(get_db)):
    item = PantryItem(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.patch("/api/pantry/{item_id}", response_model=PantryOut)
def update_pantry(item_id: int, payload: PantryCreate, db: Session = Depends(get_db)):
    item = db.get(PantryItem, item_id)
    if not item:
        raise HTTPException(404, "Pantry item not found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    db.commit()
    db.refresh(item)
    return item


@app.delete("/api/pantry/{item_id}", status_code=204)
def delete_pantry(item_id: int, db: Session = Depends(get_db)):
    item = db.get(PantryItem, item_id)
    if not item:
        raise HTTPException(404, "Pantry item not found")
    db.delete(item)
    db.commit()


@app.get("/api/favorites", response_model=list[RecipeOut])
def get_favorites(db: Session = Depends(get_db)):
    return db.scalars(select(Recipe).join(Favorite, Favorite.recipe_id == Recipe.id).order_by(Recipe.title)).all()


@app.put("/api/favorites/{recipe_id}", status_code=204)
def add_favorite(recipe_id: int, db: Session = Depends(get_db)):
    if not db.get(Recipe, recipe_id):
        raise HTTPException(404, "Recipe not found")
    if not db.scalar(select(Favorite).where(Favorite.recipe_id == recipe_id)):
        db.add(Favorite(recipe_id=recipe_id))
        db.commit()


@app.delete("/api/favorites/{recipe_id}", status_code=204)
def remove_favorite(recipe_id: int, db: Session = Depends(get_db)):
    fav = db.scalar(select(Favorite).where(Favorite.recipe_id == recipe_id))
    if fav:
        db.delete(fav)
        db.commit()


@app.get("/api/history", response_model=list[RecipeOut])
def get_history(db: Session = Depends(get_db)):
    query = select(Recipe).join(RecipeHistory, RecipeHistory.recipe_id == Recipe.id).order_by(RecipeHistory.viewed_at.desc()).limit(30)
    return db.scalars(query).unique().all()


@app.post("/api/shopping-lists/from-recipes", response_model=ShoppingListOut, status_code=201)
def create_shopping_list(recipe_ids: list[int], db: Session = Depends(get_db)):
    if not recipe_ids:
        raise HTTPException(400, "Select at least one recipe")
    recipes_found = list(db.scalars(select(Recipe).where(Recipe.id.in_(recipe_ids))))
    if len(recipes_found) != len(set(recipe_ids)):
        raise HTTPException(404, "One or more recipes were not found")
    aggregated = aggregate_ingredients([ingredient for recipe in recipes_found for ingredient in recipe.ingredients])
    pantry = [{"name": p.name, "quantity": p.quantity, "unit": p.unit} for p in db.scalars(select(PantryItem))]
    list_row = ShoppingList(name="Recipe shopping list")
    db.add(list_row)
    db.flush()
    for ingredient in aggregated:
        match = pantry_match([ingredient], [dict(p) for p in pantry])[0]
        if match["available"]:
            continue
        quantity = match["missing_quantity"] if match["missing_quantity"] is not None else ingredient.get("quantity") or 0
        db.add(ShoppingItem(list_id=list_row.id, name=ingredient["name"], quantity=quantity, unit=ingredient["unit"]))
    db.commit()
    db.refresh(list_row)
    return list_row


@app.post("/api/shopping-lists/{list_id}/items", response_model=ShoppingListOut, status_code=201)
def add_shopping_item(list_id: int, payload: ShoppingItemCreate, db: Session = Depends(get_db)):
    list_row = db.get(ShoppingList, list_id)
    if not list_row:
        raise HTTPException(404, "Shopping list not found")
    db.add(ShoppingItem(
        list_id=list_id,
        name=payload.name.strip(),
        quantity=payload.quantity,
        unit=payload.unit.strip(),
    ))
    db.commit()
    db.refresh(list_row)
    return list_row


@app.get("/api/shopping-lists", response_model=list[ShoppingListOut])
def get_shopping_lists(db: Session = Depends(get_db)):
    return db.scalars(select(ShoppingList).order_by(ShoppingList.created_at.desc())).all()


@app.patch("/api/shopping-items/{item_id}")
def check_shopping_item(item_id: int, checked: bool, db: Session = Depends(get_db)):
    item = db.get(ShoppingItem, item_id)
    if not item:
        raise HTTPException(404, "Shopping item not found")
    item.checked = checked
    db.commit()
    return {"id": item.id, "checked": item.checked}


@app.delete("/api/shopping-items/{item_id}", status_code=204)
def delete_shopping_item(item_id: int, db: Session = Depends(get_db)):
    item = db.get(ShoppingItem, item_id)
    if not item:
        raise HTTPException(404, "Shopping item not found")
    db.delete(item)
    db.commit()


@app.get("/api/shopping-lists/{list_id}/export")
def export_shopping_list(list_id: int, db: Session = Depends(get_db)):
    row = db.get(ShoppingList, list_id)
    if not row:
        raise HTTPException(404, "Shopping list not found")
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(["ingredient", "quantity", "unit", "checked", "estimated_cost"])
    for item in row.items:
        writer.writerow([item.name, item.quantity, item.unit, item.checked, item.estimated_cost or ""])
    return Response(content=stream.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="shopping-list-{list_id}.csv"'})


@app.post("/api/ai/recipes", response_model=GeneratedRecipe)
def ai_recipe(payload: GenerateRequest, db: Session = Depends(get_db)):
    try:
        generated = generate_recipe(payload)
    except AIUnavailable as exc:
        if exc.category == "configuration":
            raise HTTPException(503, str(exc)) from exc
        raise HTTPException(
            exc.status_code,
            {
                "message": str(exc),
                "category": exc.category,
            },
        ) from exc
    nutrition = (
        {**generated.nutrition_per_serving, "is_estimate": True}
        if generated.nutrition_per_serving is not None
        else None
    )
    saved = Recipe(
        title=generated.title,
        ingredients=[item.model_dump() for item in generated.ingredients],
        instructions=generated.instructions,
        servings=generated.servings,
        prep_minutes=generated.prep_time_minutes,
        source="Gemini AI (estimates)",
        is_sample=False,
        nutrition=nutrition,
    )
    db.add(saved)
    db.flush()
    db.add(RecipeHistory(recipe_id=saved.id))
    db.commit()
    db.refresh(saved)
    return generated.model_copy(update={"id": saved.id})
