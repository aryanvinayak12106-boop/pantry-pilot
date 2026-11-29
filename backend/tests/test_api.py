import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app
from app.models import Recipe
from app.schemas import GeneratedRecipe
from app.services.ai import AIUnavailable


@pytest.fixture
def client():
    test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    app.state.testing_session = TestingSession
    Base.metadata.create_all(bind=test_engine)
    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


def test_health_and_real_empty_dashboard(client):
    assert client.get("/api/health").json()["status"] == "ok"
    dashboard = client.get("/api/dashboard")
    assert dashboard.status_code == 200
    assert set(dashboard.json()) == {"recipe_count", "pantry_item_count", "favorite_count", "expiring_soon_count", "dataset_available"}


def test_unconfigured_ai_is_explicit(client, monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "gemini_api_key", None)
    assert client.post("/api/ai/recipes", json={"ingredients": []}).status_code == 422
    response = client.post("/api/ai/recipes", json={"ingredients": ["rice"]})
    assert response.status_code == 503
    assert "GEMINI_API_KEY" in response.json()["detail"]


@pytest.mark.parametrize(
    ("category", "status_code"),
    [
        ("authentication", 401),
        ("model", 502),
        ("quota", 429),
        ("server", 503),
    ],
)
def test_ai_provider_errors_are_categorized(client, monkeypatch, category, status_code):
    def fail(_request):
        raise AIUnavailable(
            "Provider diagnostic",
            status_code=status_code,
            category=category,
        )

    monkeypatch.setattr("app.main.generate_recipe", fail)
    response = client.post("/api/ai/recipes", json={"ingredients": ["rice"]})
    assert response.status_code == status_code
    assert response.json()["detail"]["category"] == category


def test_generated_recipe_is_persisted_for_favorites_and_history(client, monkeypatch):
    generated = GeneratedRecipe(
        title="Quick rice bowl",
        ingredients=[{"name": "rice", "quantity": 1, "unit": "cup"}],
        instructions=["Cook the rice."],
        servings=2,
        prep_time_minutes=5,
    )
    monkeypatch.setattr("app.main.generate_recipe", lambda _request: generated)
    response = client.post("/api/ai/recipes", json={"ingredients": ["rice"]})
    assert response.status_code == 200
    recipe_id = response.json()["id"]
    assert response.json()["title"] == "Quick rice bowl"
    assert client.get("/api/recipes").json()[0]["id"] == recipe_id
    assert client.get("/api/history").json()[0]["id"] == recipe_id


def test_recipe_pantry_favorite_and_shopping_flow(client):
    with app.state.testing_session() as db:
        recipe = Recipe(title="Tomato bowl", ingredients=[
            {"name": "tomato", "quantity": 3, "unit": "item"},
            {"name": "rice", "quantity": 2, "unit": "cup"},
        ], instructions=["Cook"], servings=2, is_sample=False)
        db.add(recipe)
        db.commit()
        recipe_id = recipe.id
    assert client.get(f"/api/recipes/{recipe_id}/scale?servings=4").json()["ingredients"][0]["quantity"] == 6
    assert client.get("/api/recipes?q=rice").json()[0]["id"] == recipe_id
    assert client.post("/api/pantry", json={"name": "tomatoes", "quantity": 1, "unit": "item"}).status_code == 201
    match = client.get(f"/api/recipes/{recipe_id}/pantry-match").json()["ingredients"]
    assert match[0]["missing_quantity"] == 2
    assert client.put(f"/api/favorites/{recipe_id}").status_code == 204
    assert len(client.get("/api/favorites").json()) == 1
    assert client.delete(f"/api/favorites/{recipe_id}").status_code == 204
    assert client.get("/api/favorites").json() == []
    assert client.put(f"/api/favorites/{recipe_id}").status_code == 204
    created = client.post("/api/shopping-lists/from-recipes", json=[recipe_id])
    assert created.status_code == 201
    items = created.json()["items"]
    assert {(item["name"], item["quantity"]) for item in items} == {("tomato", 2), ("rice", 2)}
    assert client.patch(f"/api/shopping-items/{items[0]['id']}?checked=true").status_code == 200
    manually_added = client.post(
        f"/api/shopping-lists/{created.json()['id']}/items",
        json={"name": "Lime", "quantity": 2, "unit": "piece"},
    )
    assert manually_added.status_code == 201
    lime = next(item for item in manually_added.json()["items"] if item["name"] == "Lime")
    assert client.delete(f"/api/shopping-items/{lime['id']}").status_code == 204
    assert "ingredient,quantity,unit" in client.get(f"/api/shopping-lists/{created.json()['id']}/export").text


def test_pantry_update_and_delete(client):
    created = client.post("/api/pantry", json={"name": "Rice", "quantity": 1, "unit": "kg"})
    assert created.status_code == 201
    item_id = created.json()["id"]
    updated = client.patch(
        f"/api/pantry/{item_id}",
        json={"name": "Rice", "quantity": 750, "unit": "g", "category": "Grains"},
    )
    assert updated.status_code == 200
    assert updated.json()["quantity"] == 750
    assert client.delete(f"/api/pantry/{item_id}").status_code == 204
