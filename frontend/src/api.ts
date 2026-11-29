import axios from "axios";

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000/api" });

export type Ingredient = { name: string; quantity: number | null; unit: string };
export type Recipe = {
  id: number; title: string; ingredients: Ingredient[]; instructions: string[];
  servings: number; prep_minutes: number | null; cuisine: string | null; source: string | null;
  is_sample: boolean; nutrition: Record<string, unknown> | null;
};
export type PantryItem = { id: number; name: string; quantity: number; unit: string; category: string; expires_on: string | null };
export type ShoppingItem = { id: number; name: string; quantity: number; unit: string; checked: boolean; estimated_cost: number | null };
export type ShoppingList = { id: number; name: string; items: ShoppingItem[] };
export type GeneratedRecipe = {
  id: number | null;
  title: string;
  description: string;
  ingredients: Ingredient[];
  instructions: string[];
  servings: number;
  prep_time_minutes: number | null;
  cook_time_minutes: number | null;
  difficulty: string | null;
  nutrition_per_serving: Record<string, number> | null;
  estimated_cost_inr: number | null;
  dietary_tags: string[];
  substitutions: string[];
  warnings: string[];
};
export const errorMessage = (error: unknown) => {
  if (!axios.isAxiosError(error)) return "Something went wrong.";
  const detail: unknown = error.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object" && "message" in detail) {
    const message = String(detail.message);
    if ("category" in detail) {
      const category = String(detail.category);
      if (category === "authentication") return "Gemini authentication failed. Check the GEMINI_API_KEY in backend/.env.";
      if (category === "model") return "The configured Gemini model is unavailable. Check GEMINI_MODEL in backend/.env.";
      if (category === "quota") return "Gemini quota or rate limit exceeded. Wait and retry, or review your API quota.";
      if (category === "response") return "Gemini returned an invalid recipe response. Please try again.";
      if (category === "server") return "Gemini is temporarily unavailable due to a server or network error. Please retry.";
    }
    return message;
  }
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => item && typeof item === "object" && "msg" in item ? String(item.msg) : "")
      .filter(Boolean);
    if (messages.length) return messages.join("; ");
  }
  return error.message;
};
