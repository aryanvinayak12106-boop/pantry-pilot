from datetime import date
from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Ingredient(BaseModel):
    name: str
    quantity: float | None = None
    unit: str = "item"


class RecipeOut(ORMModel):
    id: int
    title: str
    ingredients: list[Ingredient]
    instructions: list[str]
    servings: int
    prep_minutes: int | None
    cuisine: str | None
    source: str | None
    is_sample: bool
    nutrition: dict | None


class PantryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    quantity: float = Field(ge=0)
    unit: str = "item"
    category: str = "Other"
    expires_on: date | None = None


class PantryOut(PantryCreate, ORMModel):
    id: int


class ShoppingItemOut(ORMModel):
    id: int
    name: str
    quantity: float
    unit: str
    checked: bool
    estimated_cost: float | None


class ShoppingListOut(ORMModel):
    id: int
    name: str
    items: list[ShoppingItemOut]


class ShoppingItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    quantity: float = Field(ge=0)
    unit: str = Field(default="item", min_length=1, max_length=40)


class GenerateRequest(BaseModel):
    ingredients: list[str] = Field(min_length=1, max_length=30)
    avoid_ingredients: list[str] = Field(default_factory=list, max_length=30)
    servings: int = Field(default=2, ge=1, le=20)
    dietary_restrictions: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    cuisine: str | None = Field(default=None, max_length=80)
    meal_type: str | None = Field(default=None, max_length=40)
    cooking_time_minutes: int | None = Field(default=None, ge=1, le=600)
    budget_inr: float | None = Field(default=None, gt=0, le=100000)
    difficulty: str | None = Field(default=None, max_length=30)
    prompt: str | None = Field(default=None, max_length=1000)


class GeneratedRecipe(BaseModel):
    id: int | None = None
    title: str
    description: str = ""
    ingredients: list[Ingredient]
    instructions: list[str]
    servings: int = Field(ge=1, le=100)
    prep_time_minutes: int | None = Field(default=None, ge=0)
    cook_time_minutes: int | None = Field(default=None, ge=0)
    difficulty: str | None = None
    nutrition_per_serving: dict[str, float] | None = None
    estimated_cost_inr: float | None = Field(default=None, ge=0)
    dietary_tags: list[str] = Field(default_factory=list)
    substitutions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
