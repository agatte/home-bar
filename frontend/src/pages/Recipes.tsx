import { useState } from 'react';
import { Link } from 'react-router-dom';
import type { Recipe } from '../types';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';

const CATEGORIES = ['all', 'classic', 'modern', 'tiki', 'shot', 'mocktail'];

export default function Recipes() {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [favOnly, setFavOnly] = useState(false);

  const params = new URLSearchParams();
  if (search) params.set('search', search);
  if (category !== 'all') params.set('category', category);
  if (favOnly) params.set('is_favorite', 'true');
  params.set('limit', '60');

  const { data, loading, error, refetch } = useApi<{ recipes: Recipe[]; total: number }>(
    `/api/recipes/?${params.toString()}`
  );

  const recipes = data?.recipes || [];

  const toggleFavorite = async (e: React.MouseEvent, id: number) => {
    e.preventDefault();
    e.stopPropagation();
    await api.post(`/api/recipes/${id}/favorite`);
    refetch();
  };

  return (
    <div>
      {/* Header */}
      <div className="mb-10">
        <h1 className="text-4xl text-[var(--text-primary)] mb-2">Recipes</h1>
        <p className="text-[var(--text-muted)]">{data?.total || 0} cocktails in your collection</p>
      </div>

      {/* Search + Filters */}
      <div className="flex flex-wrap items-center gap-3 mb-8">
        <div className="relative flex-1 max-w-sm">
          <input
            type="text"
            placeholder="Search cocktails..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-[var(--bg-surface)] border border-[var(--border)] rounded-full px-5 py-2.5 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none transition-colors"
          />
        </div>
        <div className="flex gap-1.5">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategory(cat)}
              className={`px-4 py-2 text-xs rounded-full border transition-all duration-200 cursor-pointer capitalize ${
                category === cat
                  ? 'bg-[var(--gold-dim)] border-[var(--gold-border)] text-[var(--gold)]'
                  : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)] hover:border-[var(--border)]'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
        <button
          onClick={() => setFavOnly(!favOnly)}
          className={`px-4 py-2 text-xs rounded-full border transition-all duration-200 cursor-pointer ${
            favOnly
              ? 'bg-[var(--gold-dim)] border-[var(--gold-border)] text-[var(--gold)]'
              : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
          }`}
        >
          Favorites
        </button>
      </div>

      {loading && <p className="text-[var(--text-muted)] text-center py-20">Loading...</p>}
      {error && <p className="text-red-400 text-center py-20">{error}</p>}

      {!loading && recipes.length === 0 && (
        <div className="text-center py-24">
          <h2 className="text-2xl text-[var(--text-muted)] mb-3">No cocktails found</h2>
          <Link to="/settings" className="text-[var(--gold)] hover:text-[var(--gold-hover)] text-sm transition-colors">
            Import from TheCocktailDB
          </Link>
        </div>
      )}

      {/* Large editorial cards — 3 per row */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {recipes.map((recipe) => (
          <Link
            key={recipe.id}
            to={`/recipes/${recipe.slug}`}
            className="group relative rounded-2xl overflow-hidden cursor-pointer border border-[var(--border-subtle)] hover:border-[var(--gold-border)] transition-all duration-300"
            style={{ aspectRatio: '3/4' }}
          >
            {/* Full-bleed image */}
            {recipe.image_url ? (
              <img
                src={recipe.image_url}
                alt={recipe.name}
                className="absolute inset-0 w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
                loading="lazy"
              />
            ) : (
              <div className="absolute inset-0 bg-[var(--bg-elevated)]" />
            )}

            {/* Gradient overlay */}
            <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/30 to-transparent" />

            {/* Favorite star */}
            <button
              onClick={(e) => toggleFavorite(e, recipe.id)}
              className={`absolute top-4 right-4 z-10 text-xl transition-all duration-200 cursor-pointer ${
                recipe.is_favorite ? 'text-[var(--gold)] drop-shadow-lg' : 'text-white/40 hover:text-white/70'
              }`}
            >
              {recipe.is_favorite ? '\u2605' : '\u2606'}
            </button>

            {/* Content overlay at bottom */}
            <div className="absolute bottom-0 left-0 right-0 p-5 z-10">
              <h3 className="text-xl font-medium text-white mb-2 tracking-tight"
                style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
                {recipe.name}
              </h3>
              <div className="flex items-center gap-3">
                <span className="text-xs px-2.5 py-1 bg-white/10 backdrop-blur-sm text-white/70 rounded-full capitalize">
                  {recipe.category}
                </span>
                {recipe.glass_type && (
                  <span className="text-xs text-white/40">{recipe.glass_type}</span>
                )}
                <span className="text-xs text-white/30 ml-auto">
                  {recipe.ingredient_count} ingredients
                </span>
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
