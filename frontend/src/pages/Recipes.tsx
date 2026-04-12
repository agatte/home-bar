import { useState } from 'react';
import { Link } from 'react-router-dom';
import type { Recipe } from '../types';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';

const CATEGORIES = ['all', 'classic', 'modern', 'tiki', 'shot', 'mocktail', 'other'];

export default function Recipes() {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [favOnly, setFavOnly] = useState(false);

  const params = new URLSearchParams();
  if (search) params.set('search', search);
  if (category !== 'all') params.set('category', category);
  if (favOnly) params.set('is_favorite', 'true');
  params.set('limit', '100');

  const { data, loading, error, refetch } = useApi<{ recipes: Recipe[]; total: number }>(
    `/api/recipes/?${params.toString()}`
  );

  const recipes = data?.recipes || [];

  const toggleFavorite = async (id: number) => {
    await api.post(`/api/recipes/${id}/favorite`);
    refetch();
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Recipes</h1>
          <p className="text-sm text-slate-400">{data?.total || 0} recipes</p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-4">
        <input
          type="text"
          placeholder="Search recipes..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-md px-3 py-1.5 text-sm text-slate-200 placeholder-slate-500 focus:border-amber-500 focus:outline-none w-64"
        />
        <div className="flex gap-1">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`px-3 py-1.5 text-xs rounded-md border capitalize transition-colors ${
                category === cat
                  ? 'bg-amber-500/20 border-amber-500/50 text-amber-300'
                  : 'bg-slate-800 border-slate-700 text-slate-400 hover:text-slate-200'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
        <button
          onClick={() => setFavOnly(!favOnly)}
          className={`px-3 py-1.5 text-sm rounded-md border transition-colors ${
            favOnly
              ? 'bg-amber-500/20 border-amber-500/50 text-amber-300'
              : 'bg-slate-800 border-slate-700 text-slate-400 hover:text-slate-200'
          }`}
        >
          Favorites
        </button>
      </div>

      {loading && <p className="text-slate-500 text-center py-12">Loading recipes...</p>}
      {error && <p className="text-red-400 text-center py-12">{error}</p>}

      {!loading && recipes.length === 0 && (
        <div className="text-center py-16">
          <p className="text-slate-500 mb-2">No recipes found</p>
          <p className="text-slate-600 text-sm">
            Go to Settings to seed recipes from TheCocktailDB
          </p>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
        {recipes.map((recipe) => (
          <div
            key={recipe.id}
            className="bg-slate-800 rounded-lg border border-slate-700 hover:border-slate-600 transition-colors overflow-hidden"
          >
            {recipe.image_url && (
              <Link to={`/recipes/${recipe.slug}`}>
                <img
                  src={recipe.image_url}
                  alt={recipe.name}
                  className="w-full h-40 object-cover"
                  loading="lazy"
                />
              </Link>
            )}
            <div className="p-3">
              <div className="flex items-start justify-between gap-2">
                <Link to={`/recipes/${recipe.slug}`} className="min-w-0">
                  <h3 className="text-sm font-semibold text-slate-200 hover:text-amber-400 transition-colors truncate">
                    {recipe.name}
                  </h3>
                </Link>
                <button
                  onClick={() => toggleFavorite(recipe.id)}
                  className={`shrink-0 text-lg leading-none ${recipe.is_favorite ? 'text-amber-400' : 'text-slate-600 hover:text-slate-400'}`}
                  title={recipe.is_favorite ? 'Unfavorite' : 'Favorite'}
                >
                  {recipe.is_favorite ? '\u2605' : '\u2606'}
                </button>
              </div>
              <div className="flex items-center gap-2 mt-1.5">
                <span className="text-xs px-1.5 py-0.5 bg-slate-700/50 text-slate-400 rounded capitalize">
                  {recipe.category}
                </span>
                {recipe.glass_type && (
                  <span className="text-xs text-slate-500">{recipe.glass_type}</span>
                )}
                <span className="text-xs text-slate-600 ml-auto">
                  {recipe.ingredient_count} ingredients
                </span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
