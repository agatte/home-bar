import { useParams, Link } from 'react-router-dom';
import type { Recipe } from '../types';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';

export default function RecipeDetail() {
  const { slug } = useParams<{ slug: string }>();
  const { data: recipe, loading, error, refetch } = useApi<Recipe>(
    `/api/recipes/${slug}`
  );

  const toggleFavorite = async () => {
    if (!recipe) return;
    await api.post(`/api/recipes/${recipe.id}/favorite`);
    refetch();
  };

  if (loading) return <p className="text-slate-500 text-center py-12">Loading...</p>;
  if (error) return <p className="text-red-400 text-center py-12">{error}</p>;
  if (!recipe) return <p className="text-slate-500 text-center py-12">Recipe not found</p>;

  return (
    <div className="max-w-3xl mx-auto">
      <Link to="/recipes" className="text-sm text-slate-400 hover:text-slate-200 mb-4 inline-block">
        &larr; Back to recipes
      </Link>

      <div className="flex gap-6 mb-6">
        {recipe.image_url && (
          <img
            src={recipe.image_url}
            alt={recipe.name}
            className="w-48 h-48 rounded-lg object-cover shrink-0"
          />
        )}
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold text-slate-100">{recipe.name}</h1>
            <button
              onClick={toggleFavorite}
              className={`text-2xl ${recipe.is_favorite ? 'text-amber-400' : 'text-slate-600 hover:text-slate-400'}`}
            >
              {recipe.is_favorite ? '\u2605' : '\u2606'}
            </button>
          </div>
          <div className="flex items-center gap-2 mt-2">
            <span className="text-xs px-2 py-1 bg-slate-700/50 text-slate-400 rounded capitalize">
              {recipe.category}
            </span>
            {recipe.glass_type && (
              <span className="text-xs px-2 py-1 bg-slate-700/50 text-slate-400 rounded">
                {recipe.glass_type}
              </span>
            )}
            <span className="text-xs text-slate-500">
              Made {recipe.times_made} time{recipe.times_made !== 1 ? 's' : ''}
            </span>
          </div>
          {recipe.source === 'cocktaildb' && (
            <span className="text-xs text-slate-600 mt-1 block">Source: TheCocktailDB</span>
          )}
        </div>
      </div>

      {/* Ingredients */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-4 mb-4">
        <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-3">
          Ingredients
        </h2>
        <ul className="space-y-2">
          {recipe.ingredients?.map((ri) => (
            <li key={ri.id} className="flex items-center gap-2">
              <span className={`text-sm ${ri.is_garnish ? 'text-slate-500 italic' : 'text-slate-200'}`}>
                {ri.amount != null && (
                  <span className="font-mono text-amber-400 mr-1">
                    {Number.isInteger(ri.amount) ? ri.amount : ri.amount.toFixed(1)}
                  </span>
                )}
                {ri.unit && <span className="text-slate-400 mr-1">{ri.unit}</span>}
                {ri.ingredient_name}
              </span>
              {ri.is_optional && <span className="text-xs text-slate-600">(optional)</span>}
              {ri.is_garnish && <span className="text-xs text-slate-600">(garnish)</span>}
            </li>
          ))}
        </ul>
      </div>

      {/* Instructions */}
      <div className="bg-slate-800 rounded-lg border border-slate-700 p-4 mb-4">
        <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-3">
          Instructions
        </h2>
        <p className="text-sm text-slate-300 whitespace-pre-line leading-relaxed">
          {recipe.instructions}
        </p>
      </div>

      {recipe.notes && (
        <div className="bg-slate-800 rounded-lg border border-slate-700 p-4">
          <h2 className="text-sm font-semibold text-slate-300 uppercase tracking-wider mb-3">
            Notes
          </h2>
          <p className="text-sm text-slate-400">{recipe.notes}</p>
        </div>
      )}
    </div>
  );
}
