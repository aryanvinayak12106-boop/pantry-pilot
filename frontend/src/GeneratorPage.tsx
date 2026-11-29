import { FormEvent, useState } from "react";
import { ChefHat, LoaderCircle, Sparkles } from "lucide-react";
import { api, errorMessage, GeneratedRecipe } from "./api";
import "./generator.css";

const diets = ["Vegetarian", "Vegan", "Eggetarian", "High protein", "Low calorie", "Dairy free", "Gluten free"];
const mealTypes = ["Breakfast", "Lunch", "Dinner", "Snack", "Dessert"];

function splitItems(value: string) {
  return value.split(",").map((item) => item.trim()).filter(Boolean);
}

export default function GeneratorPage() {
  const [ingredients, setIngredients] = useState("");
  const [avoid, setAvoid] = useState("");
  const [allergies, setAllergies] = useState("");
  const [dietary, setDietary] = useState<string[]>([]);
  const [mealType, setMealType] = useState("");
  const [cuisine, setCuisine] = useState("");
  const [servings, setServings] = useState(2);
  const [time, setTime] = useState("");
  const [budget, setBudget] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [prompt, setPrompt] = useState("");
  const [recipe, setRecipe] = useState<GeneratedRecipe | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const available = splitItems(ingredients);
    if (!available.length) {
      setError("Enter at least one ingredient you have.");
      return;
    }

    setLoading(true);
    setError("");
    setNotice("");
    setRecipe(null);
    try {
      const response = await api.post<GeneratedRecipe>("/ai/recipes", {
        ingredients: available,
        avoid_ingredients: splitItems(avoid),
        allergies: splitItems(allergies),
        dietary_restrictions: dietary,
        servings,
        meal_type: mealType || null,
        cuisine: cuisine.trim() || null,
        cooking_time_minutes: time ? Number(time) : null,
        budget_inr: budget ? Number(budget) : null,
        difficulty: difficulty || null,
        prompt: prompt.trim() || null,
      });
      setRecipe(response.data);
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setLoading(false);
    }
  }

  function toggleDiet(option: string) {
    setDietary((current) => current.includes(option)
      ? current.filter((value) => value !== option)
      : [...current, option]);
  }

  async function saveFavorite() {
    if (!recipe?.id) return;
    try {
      await api.put(`/favorites/${recipe.id}`);
      setNotice("Saved to favorites.");
    } catch (reason) {
      setError(errorMessage(reason));
    }
  }

  async function createShoppingList() {
    if (!recipe?.id) return;
    try {
      await api.post("/shopping-lists/from-recipes", [recipe.id]);
      setNotice("Shopping list created with pantry quantities subtracted.");
    } catch (reason) {
      setError(errorMessage(reason));
    }
  }

  return <section>
    <div className="page-title">
      <div><p className="eyebrow">PERSONALIZED WITH AI</p><h1>Make a recipe from what you have.</h1><p className="subtitle">Your ingredients guide the idea; all quantities and nutrition are estimates.</p></div>
    </div>
    <div className="generator-layout">
      <form className="panel generator-form" onSubmit={(event) => void submit(event)}>
        <label>Ingredients you have
          <input required value={ingredients} onChange={(event) => setIngredients(event.target.value)} placeholder="eggs, rice, onion, tomato"/>
          <small>Separate ingredients with commas.</small>
        </label>
        <label>Ingredients to avoid<input value={avoid} onChange={(event) => setAvoid(event.target.value)} placeholder="mushrooms, cilantro"/></label>
        <label>Allergies<input value={allergies} onChange={(event) => setAllergies(event.target.value)} placeholder="peanuts, shellfish"/></label>
        <fieldset><legend>Dietary preferences</legend><div className="diet-options">{diets.map((diet) => <label key={diet}><input type="checkbox" checked={dietary.includes(diet)} onChange={() => toggleDiet(diet)}/>{diet}</label>)}</div></fieldset>
        <div className="form-pair">
          <label>Meal type<select value={mealType} onChange={(event) => setMealType(event.target.value)}><option value="">Any</option>{mealTypes.map((meal) => <option key={meal}>{meal}</option>)}</select></label>
          <label>Cuisine<input value={cuisine} onChange={(event) => setCuisine(event.target.value)} placeholder="Any"/></label>
        </div>
        <div className="form-pair">
          <label>Servings<input type="number" min="1" max="20" required value={servings} onChange={(event) => setServings(Number(event.target.value))}/></label>
          <label>Max time (minutes)<input type="number" min="1" max="600" value={time} onChange={(event) => setTime(event.target.value)} placeholder="Any"/></label>
        </div>
        <div className="form-pair">
          <label>Budget (INR)<input type="number" min="1" step="any" value={budget} onChange={(event) => setBudget(event.target.value)} placeholder="Optional"/></label>
          <label>Difficulty<select value={difficulty} onChange={(event) => setDifficulty(event.target.value)}><option value="">Any</option><option>Easy</option><option>Medium</option><option>Hard</option></select></label>
        </div>
        <label>What are you in the mood for?<textarea rows={3} value={prompt} onChange={(event) => setPrompt(event.target.value)} placeholder="Something spicy and quick..."/></label>
        <button className="button primary full" disabled={loading}>{loading ? <LoaderCircle className="spin" size={16}/> : <Sparkles size={16}/>} {loading ? "Creating your recipe..." : "Generate recipe"}</button>
        <p className="generator-disclaimer">Check ingredient labels and cross-contamination risks for allergies. AI suggestions are not a guarantee of safety.</p>
      </form>
      <div className="generator-result">
        {error && <div role="alert" className="inline-notice">{error}</div>}
        {notice && <div role="status" className="inline-notice">{notice}</div>}
        {!recipe && !error && <div className="empty-panel small"><div className="empty-icon"><ChefHat/></div><h2>Your next meal starts here</h2><p>Enter your ingredients and generate a recipe idea tailored to your preferences.</p></div>}
        {recipe && <article className="panel generated-card">
          <p className="eyebrow">AI-GENERATED · ESTIMATES ONLY</p><h2>{recipe.title}</h2><p>{recipe.description}</p>
          <div className="generated-meta">{recipe.servings} servings{recipe.prep_time_minutes !== null ? ` · ${recipe.prep_time_minutes} min prep` : ""}{recipe.cook_time_minutes !== null ? ` · ${recipe.cook_time_minutes} min cook` : ""}{recipe.difficulty ? ` · ${recipe.difficulty}` : ""}</div>
          {recipe.estimated_cost_inr !== null && <p>Estimated cost: ₹{recipe.estimated_cost_inr.toFixed(2)}</p>}
          {recipe.nutrition_per_serving && <p>Estimated nutrition per serving: {Object.entries(recipe.nutrition_per_serving).map(([name, value]) => `${name.replace(/_/g, " ")} ${value}`).join(" · ")}</p>}
          {recipe.dietary_tags.length > 0 && <p className="recipe-tags">{recipe.dietary_tags.join(" · ")}</p>}
          <h3>Ingredients</h3><ul>{recipe.ingredients.map((item, index) => <li key={`${item.name}-${index}`}>{item.quantity ?? "—"} {item.unit} {item.name}</li>)}</ul>
          <h3>Instructions</h3><ol>{recipe.instructions.map((step, index) => <li key={index}>{step}</li>)}</ol>
          {recipe.substitutions.length > 0 && <><h3>Possible substitutions</h3><ul>{recipe.substitutions.map((item, index) => <li key={index}>{item}</li>)}</ul></>}
          {recipe.warnings.length > 0 && <div className="alert" role="note">{recipe.warnings.join(" ")}</div>}
          {recipe.id !== null && <div className="generated-actions">
            <button className="button outline" onClick={() => void saveFavorite()}>Save favorite</button>
            <button className="button primary" onClick={() => void createShoppingList()}>Add missing ingredients to list</button>
          </div>}
        </article>}
      </div>
    </div>
  </section>;
}
