export interface Ingredient {
  id: number;
  name: string;
  category: string;
  parent_id: number | null;
  strength: number | null;
  description: string | null;
  children?: Ingredient[];
}

export interface Bottle {
  id: number;
  name: string;
  ingredient_id: number;
  ingredient_name: string | null;
  brand: string | null;
  volume_ml: number;
  current_amount_pct: number;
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
