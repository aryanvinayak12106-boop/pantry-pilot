import json
import logging
import re

from pydantic import ValidationError

from app.config import settings
from app.schemas import GeneratedRecipe, GenerateRequest
from app.services.ingredients import normalize_name


class AIUnavailable(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        status_code: int = 503,
        category: str = "server",
        provider_code: str | int | None = None,
        provider_status: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.category = category
        self.provider_code = provider_code
        self.provider_status = provider_status


logger = logging.getLogger("pantrypilot.gemini")


def classify_provider_error(exc: Exception) -> tuple[str, int, str | int | None, str | None]:
    code = getattr(exc, "code", None)
    status = getattr(exc, "status", None)
    code_text = str(code).upper() if code is not None else ""
    status_text = str(status).upper() if status is not None else ""

    if code in (401, 403) or code_text in ("401", "403") or "UNAUTHENTICATED" in code_text or "PERMISSION_DENIED" in code_text:
        return "authentication", 401, code, status
    if code == 404 or code_text == "404" or "NOT_FOUND" in status_text:
        return "model", 502, code, status
    if code == 429 or code_text == "429" or "RESOURCE_EXHAUSTED" in code_text or "RESOURCE_EXHAUSTED" in status_text:
        return "quota", 429, code, status
    if isinstance(exc, TimeoutError) or "DEADLINE_EXCEEDED" in status_text or "UNAVAILABLE" in status_text:
        return "server", 503, code, status
    return "server", 502, code, status


def normalize_substitutions(value: object) -> list[str]:
    if not isinstance(value, list):
        return []

    normalized: list[str] = []
    for item in value:
        if isinstance(item, str):
            normalized.append(item)
        elif isinstance(item, dict):
            parts = [
                f"{key}: {detail}"
                for key, detail in item.items()
                if detail is not None
            ]
            if parts:
                normalized.append("; ".join(parts))
    return normalized


def validate_restrictions(recipe: GeneratedRecipe, request: GenerateRequest) -> GeneratedRecipe:
    restrictions = request.allergies + request.avoid_ingredients
    for restricted in restrictions:
        normalized = normalize_name(restricted)
        if not normalized:
            continue
        pattern = re.compile(rf"\b{re.escape(normalized)}\b")
        if any(pattern.search(normalize_name(item.name)) for item in recipe.ingredients):
            raise ValueError("Generated ingredients conflict with an allergy or avoid-list item")

    warnings = list(recipe.warnings)
    warnings.append(
        "AI-generated recipe: verify ingredient labels and cross-contamination risks; "
        "this suggestion cannot guarantee allergy safety."
    )
    return recipe.model_copy(update={"warnings": list(dict.fromkeys(warnings))})


def generate_recipe(request: GenerateRequest) -> GeneratedRecipe:
    if not settings.gemini_api_key:
        raise AIUnavailable(
            "Gemini is not configured. Set GEMINI_API_KEY in backend/.env.",
            status_code=503,
            category="configuration",
        )
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise AIUnavailable("Gemini support is unavailable. Install backend requirements and retry.") from exc

    from google.genai.errors import APIError

    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options=types.HttpOptions(timeout=120000),
    )
    prompt = (
        "Create a practical recipe. Return only valid JSON with fields: title, description, "
        "ingredients (array of {name, quantity, unit}), instructions (array of strings), "
        "servings, prep_time_minutes, cook_time_minutes, difficulty, nutrition_per_serving "
        "(object with calories, protein_g, carbs_g, fat_g or null), estimated_cost_inr or null, "
        "dietary_tags, substitutions, warnings. Nutrition and cost are estimates, never verified. "
        "Do not claim allergy safety; include a warning to verify labels and cross-contamination. "
        f"Available ingredients: {request.ingredients}. "
        f"Do not use these ingredients: {request.avoid_ingredients}. "
        f"Allergies (strictly exclude): {request.allergies}. "
        f"Dietary restrictions: {request.dietary_restrictions}. "
        f"Servings: {request.servings}. Cuisine: {request.cuisine or 'any'}. "
        f"Meal type: {request.meal_type or 'any'}. "
        f"Maximum cooking time minutes: {request.cooking_time_minutes or 'unspecified'}. "
        f"Budget INR: {request.budget_inr or 'unspecified'}. "
        f"Difficulty: {request.difficulty or 'any'}. "
        f"Additional request: {request.prompt or 'none'}."
    )
    config = types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.2,
    )

    models = [settings.gemini_model]
    if "gemini-3.5-flash-lite" not in models:
        models.append("gemini-3.5-flash-lite")

    invalid_response = False
    last_error: AIUnavailable | None = None
    for attempt in range(2):
        corrected_prompt = prompt if attempt == 0 else (
            prompt + "\nThe previous response was invalid. Return corrected JSON "
            "matching every required field and type. Do not include markdown."
        )
        for model in models:
            try:
                response = client.models.generate_content(
                    model=model,
                    contents=corrected_prompt,
                    config=config,
                )
            except (APIError, TimeoutError) as exc:
                category, status_code, provider_code, provider_status = classify_provider_error(exc)
                logger.warning(
                    "Gemini request failed type=%s model=%s http_status=%s provider_code=%s provider_status=%s",
                    type(exc).__name__,
                    model,
                    status_code,
                    provider_code if provider_code is not None else "unknown",
                    provider_status if provider_status else "unknown",
                )
                if category == "authentication":
                    last_error = AIUnavailable(
                        "Gemini authentication failed. Check GEMINI_API_KEY in backend/.env.",
                        status_code=401,
                        category=category,
                        provider_code=provider_code,
                        provider_status=provider_status,
                    )
                elif category == "model":
                    last_error = AIUnavailable(
                        "The configured Gemini model is unavailable. Check GEMINI_MODEL in backend/.env.",
                        status_code=502,
                        category=category,
                        provider_code=provider_code,
                        provider_status=provider_status,
                    )
                elif category == "quota":
                    last_error = AIUnavailable(
                        "Gemini quota or rate limit exceeded. Wait and retry, or review your API quota.",
                        status_code=429,
                        category=category,
                        provider_code=provider_code,
                        provider_status=provider_status,
                    )
                else:
                    last_error = AIUnavailable(
                        "Gemini could not complete the request due to a server or network error. Please retry.",
                        status_code=status_code,
                        category=category,
                        provider_code=provider_code,
                        provider_status=provider_status,
                    )
                continue

            try:
                if not response.text:
                    raise ValueError("Gemini returned an empty response")
                response_data = json.loads(response.text)
                if isinstance(response_data, dict) and "substitutions" in response_data:
                    response_data["substitutions"] = normalize_substitutions(
                        response_data["substitutions"]
                    )
                recipe = GeneratedRecipe.model_validate(response_data)
                return validate_restrictions(recipe, request)
            except ValidationError as exc:
                invalid_response = True
                logger.warning(
                    "Gemini returned a schema-invalid recipe response model=%s attempt=%s error_fields=%s",
                    model,
                    attempt + 1,
                    [item["loc"] for item in exc.errors(include_url=False)],
                )
            except ValueError as exc:
                invalid_response = True
                logger.warning(
                    "Gemini returned an invalid recipe response model=%s attempt=%s type=%s",
                    model,
                    attempt + 1,
                    type(exc).__name__,
                )

    if invalid_response:
        raise AIUnavailable(
            "Gemini returned a response that did not match the recipe format. Please try again.",
            status_code=502,
            category="response",
        )
    if last_error is not None:
        raise last_error
    raise AIUnavailable("Gemini could not generate a valid recipe. Please try again.")
