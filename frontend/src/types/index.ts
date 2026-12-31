export type StockUnit = 'ml' | 'count' | 'g' | 'on_hand';
export interface Ingredient {
  suggested_unit?: StockUnit;
  id: number;
  name: string;
  category: string;
  parent_id: number | null;
  strength: number | null;
  description: string | null;
  children?: Ingredient[];
}

export interface Bottle {
  stock_unit?: StockUnit;
  quantity?: number | null;
  staple?: boolean;
  id: number;
  name: string;
  ingredient_id: number;
  ingredient_name: string | null;
  ingredient_type: string | null;
  brand: string | null;
  volume_ml: number;
  current_amount_pct: number;
  remaining_ml?: number | null;
  cost: number | null;
  purchase_date: string | null;
  barcode: string | null;
  notes: string | null;
  is_active: boolean;
  low_stock_threshold: number;
  created_at: string | null;
  updated_at: string | null;
}

export interface RecipeIngredient {
  id: number;
  ingredient_id: number;
  ingredient_name: string;
  amount: number | null;
  unit: string | null;
  original_text: string | null;
  is_optional: boolean;
  is_garnish: boolean;
  sort_order: number;
}

export interface Recipe {
  flavors: string[];
  id: number;
  name: string;
  slug: string;
  category: string;
  glass_type: string | null;
  instructions: string;
  notes: string | null;
  image_url: string | null;
  color_hex: string | null;
  source: string;
  source_id: string | null;
  is_favorite: boolean;
  times_made: number;
  ingredient_count: number;
  ingredients?: RecipeIngredient[];
  created_at: string | null;
  updated_at: string | null;
}

export interface SpiritFamily {
  id: number;
  name: string;
}

export interface MissingIngredient {
  ingredient_id: number;
  ingredient_name: string;
  has_substitute: boolean;
  substitute_name: string | null;
  substitute_notes: string | null;
}

export type Readiness = 'ready' | 'swap' | 'review' | 'missing';
export type MenuOption = Pick<Recipe, 'id' | 'name' | 'category'> & {
  ready: boolean; one_away?: number | null; availability: Readiness; reasons: string[];
};

export interface RecipeSuggestion {
  availability: Readiness;
  reasons: string[];
  shared_flavors: string[];
  ingredient_names: string[];
  rare_required_count: number;
  ignored_required_count: number;
  recipe: Recipe;
  matched_count: number;
  total_required: number;
  truly_missing_count: number;
  missing_ingredients: MissingIngredient[];
}

export interface IngredientAvailability {
  line_id: number;
  in_stock: boolean;
  bottles?: { id: number; name: string }[];
  required_ml?: number | null;
  short_ml?: number;
  stock_unit?: StockUnit;
  required_amount?: number | null;
  short_amount?: number;
  staple?: boolean;
  adjusted?: boolean;
  ingredient_id: number;
  ingredient_name: string;
  status: 'have' | 'substitute' | 'missing' | 'optional' | 'rare' | 'ignored';
  substitute_name: string | null;
  substitute_notes: string | null;
  is_garnish: boolean;
  is_optional: boolean;
}

export interface RecipeAvailability {
  matched_count: number;
  total_required: number;
  truly_missing_count: number;
  ingredients: IngredientAvailability[];
}

export interface ShoppingListItem {
  ingredient_id: number;
  ingredient_name: string;
  ingredient_category: string;
  unlocks_count: number;
  unlocked_recipes: string[];
}

export type OrderStatus = 'pending' | 'making' | 'ready' | 'delivered' | 'cancelled';

export interface Order {
  id: number;
  session_id: number | null;
  recipe_id: number;
  recipe_name: string;
  guest_name: string;
  status: OrderStatus;
  notes: string | null;
  created_at: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface PartySession {
  ordering_guests?: number;
  id: number;
  name: string;
  started_at: string;
  menu_recipe_ids: number[] | null;
  order_counts: Record<string, number>;
}

export interface PartyState {
  last_call?: boolean;
  active: boolean;
  session: PartySession | null;
  venmo_username: string | null;
}

export interface PartyMenuRecipe {
  id: number;
  name: string;
  slug: string;
  category: string;
  glass_type: string | null;
  image_url: string | null;
  color_hex: string | null;
}
