export type Diet = 'none' | 'vegetarian' | 'vegan';

export interface Ingredient {
  id: number;
  name: string;
  unit: string;
  unit_price: string;
  dietary_class: string;
}

export interface RecipeSummary {
  id: number;
  title: string;
  servings: number;
  eligible_diets: Diet[];
  estimated_cost: string;
  currency: 'TRY';
}

export interface RecipeDetail extends RecipeSummary {
  instructions: string;
  ingredients: {
    ingredient: Ingredient;
    quantity: string;
  }[];
}

export interface Preferences {
  budget: string;
  household_size: number;
  dinner_count: number;
  dietary_preference: Diet;
}

export interface BudgetSummary {
  budget: string;
  estimated_total: string;
  remaining_budget: string;
  over_budget: boolean;
  currency: 'TRY';
}

export interface ActivePlan {
  id: number;
  preferences: Preferences;
  meals: {
    day: number;
    recipe_id: number;
    title: string;
    servings: number;
  }[];
  summary: BudgetSummary;
}

export interface PantryItem {
  ingredient: Ingredient;
  available_quantity: string;
}

export interface GroceryLine {
  ingredient_id: number;
  name: string;
  unit: string;
  required_quantity: string;
  available_quantity: string;
  covered_quantity: string;
  purchase_quantity: string;
  unit_price: string;
  estimated_cost: string;
}

export interface GroceryResult {
  plan_id: number;
  items: GroceryLine[];
  summary: BudgetSummary;
}

export interface PlanResult {
  plan: ActivePlan;
  grocery_list: GroceryResult;
}

const BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://localhost:8000/api/v1'
).replace(/\/$/, '');

export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const headers = new Headers(options.headers);

  if (options.body) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(
      body?.error?.message ||
      `Request failed (${response.status}).`
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const money = (value: string | number) =>
  new Intl.NumberFormat('en-TR', {
    style: 'currency',
    currency: 'TRY',
  }).format(Number(value));
