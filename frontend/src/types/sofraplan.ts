
export interface RecipeIngredient {
  ingredientId: string;
  name: string;
  quantity: number;
  unit: string;
}

export interface Recipe {
  id: string;
  name: string;
  description: string;
  imageUrl?: string;
  servings: number;
  prepTimeMinutes?: number;
  cookTimeMinutes?: number;
  ingredients: RecipeIngredient[];
  instructions: string[];
  dietaryTags: string[];
  estimatedCost: number;
}

export interface PantryItem {
  id: string;
  ingredientId: string;
  name: string;
  quantity: number;
  unit: string;
}

export interface PlanPreferences {
  budget: number;
  householdSize: number;
  dinnerCount: number;
  dietaryPreference: string;
}

export interface MealPlanDay {
  dayNumber: number;
  recipe: Recipe;
}

export interface GroceryItem {
  ingredientId: string;
  name: string;
  unit: string;
  requiredQuantity: number;
  pantryQuantity: number;
  purchaseQuantity: number;
  estimatedUnitPrice: number;
  estimatedCost: number;
}
