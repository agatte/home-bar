import DrinkImage from '../components/DrinkImage';
import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import type { Recipe, SpiritFamily } from '../types';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';

const CATEGORIES = ['all', 'classic', 'modern', 'tiki', 'shot', 'mocktail'];
const SORT_OPTIONS = [
  { value: 'name', label: 'A\u2013Z' },
  { value: 'newest', label: 'Newest' },
  { value: 'most_made', label: 'Most Made' },
  { value: 'fewest_ingredients', label: 'Simplest' },
];
const PAGE_SIZE = 60;

export default function Recipes() {
  // Filter state
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('all');
  const [favOnly, setFavOnly] = useState(false);
  const [makeable, setMakeable] = useState(false);
  const [spirit, setSpirit] = useState<string | null>(null);
  const [glassType, setGlassType] = useState<string | null>(null);
  const [sortBy, setSortBy] = useState('name');
  const [showFilters, setShowFilters] = useState(false);

  // Pagination state
  const [page, setPage] = useState({ key: '', offset: 0 });
  const [result, setResult] = useState({ key: '', recipes: [] as Recipe[], total: 0, offset: -1, error: '' });

  // Fetch filter options
  const { data: spiritData } = useApi<{ spirit_families: SpiritFamily[] }>(
    '/api/recipes/spirit-families'
  );
  const { data: glassData } = useApi<{ glass_types: string[] }>(
    '/api/recipes/glass-types'
  );

  // Build recipe query
  const params = new URLSearchParams();
  if (search) params.set('search', search);
  if (category !== 'all') params.set('category', category);
  if (favOnly) params.set('is_favorite', 'true');
  if (makeable) params.set('makeable', 'true');
  if (spirit) params.set('spirit', spirit);
  if (glassType) params.set('glass_type', glassType);
  if (sortBy !== 'name') params.set('sort_by', sortBy);
  const key = params.toString();
  if (page.key !== key) setPage({ key, offset: 0 });
  const offset = page.key === key ? page.offset : 0;
  const allRecipes = result.key === key ? result.recipes : [];
  const total = result.key === key ? result.total : 0;
  const loading = result.key !== key || result.offset !== offset;
  const error = !loading && result.error;

  useEffect(() => {
    let current = true;
    const path = `/api/recipes/?${key}&limit=${PAGE_SIZE}&offset=${offset}`;
    api.get<{ recipes: Recipe[]; total: number }>(path).then(data => {
      if (!current) return;
      setResult(prev => ({
        key, offset, total: data.total, error: '',
        recipes: [...(prev.key === key ? prev.recipes.slice(0, offset) : []), ...data.recipes],
      }));
    }).catch(err => {
      if (current) setResult(prev => ({
        key, offset, error: err.message, recipes: prev.key === key ? prev.recipes : [],
        total: prev.key === key ? prev.total : 0,
      }));
    });
    return () => { current = false; };
  }, [key, offset, page]);

  const spiritFamilies = spiritData?.spirit_families || [];
  const glassTypes = glassData?.glass_types || [];

  // Count active "extra" filters for badge
  const extraFilterCount =
    (spirit ? 1 : 0) + (glassType ? 1 : 0) + (sortBy !== 'name' ? 1 : 0);

  const toggleFavorite = async (e: React.MouseEvent, id: number) => {
    e.preventDefault();
    e.stopPropagation();
    try {
      const updated = await api.post<{ is_favorite: boolean }>(`/api/recipes/${id}/favorite`);
      if (favOnly) {
        setPage({ key, offset: 0 });
      } else {
        setResult(prev => ({ ...prev, recipes: prev.recipes.map(r =>
          r.id === id ? { ...r, is_favorite: updated.is_favorite } : r) }));
      }
    } catch {
      setResult(prev => ({ ...prev, error: 'Could not save favorite. Please try again.' }));
    }
  };

  return (
    <div>
      {/* Header */}
      <div className="mb-10">
        <h1 className="text-4xl text-[var(--text-primary)] mb-2">Recipes</h1>
        <p className="text-[var(--text-muted)]">{total} cocktails in your collection</p>
      </div>

      {/* Row 1: Search + main filters */}
      <div className="flex flex-wrap items-center gap-3 mb-3">
        <div className="relative w-full sm:flex-1 sm:min-w-48 max-w-sm">
          <input
            type="text"
            aria-label="Search cocktails" placeholder="Search cocktails..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-[var(--bg-surface)] border border-[var(--border)] rounded-full px-5 py-2.5 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none transition-colors"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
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
        <button
          onClick={() => setMakeable(!makeable)}
          className={`px-4 py-2 text-xs rounded-full border transition-all duration-200 cursor-pointer ${
            makeable
              ? 'bg-[var(--success-dim)] border-emerald-500/30 text-emerald-400'
              : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
          }`}
        >
          Can Make
        </button>
        <button
          onClick={() => setShowFilters(!showFilters)}
          className={`px-4 py-2 text-xs rounded-full border transition-all duration-200 cursor-pointer ${
            showFilters || extraFilterCount > 0
              ? 'bg-[var(--gold-dim)] border-[var(--gold-border)] text-[var(--gold)]'
              : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
          }`}
        >
          Filters{extraFilterCount > 0 && ` (${extraFilterCount})`}
        </button>
      </div>

      {/* Row 2: Expanded filters */}
      {showFilters && (
        <div className="flex flex-wrap items-center gap-3 mb-3 pb-5 border-b border-[var(--border-subtle)]">
          {/* Spirit pills */}
          {spiritFamilies.length > 0 && (
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-[var(--text-muted)] mr-1">Spirit:</span>
              <button
                onClick={() => setSpirit(null)}
                className={`px-3 py-1.5 text-xs rounded-full border transition-all duration-200 cursor-pointer ${
                  spirit === null
                    ? 'bg-[var(--gold-dim)] border-[var(--gold-border)] text-[var(--gold)]'
                    : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                }`}
              >
                All
              </button>
              {spiritFamilies.map((sf) => (
                <button
                  key={sf.id}
                  onClick={() => setSpirit(spirit === sf.name ? null : sf.name)}
                  className={`px-3 py-1.5 text-xs rounded-full border transition-all duration-200 cursor-pointer ${
                    spirit === sf.name
                      ? 'bg-[var(--gold-dim)] border-[var(--gold-border)] text-[var(--gold)]'
                      : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                  }`}
                >
                  {sf.name}
                </button>
              ))}
            </div>
          )}

          {/* Glass type dropdown */}
          {glassTypes.length > 0 && (
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-[var(--text-muted)] mr-1">Glass:</span>
              <select
                value={glassType || ''}
                onChange={(e) => setGlassType(e.target.value || null)}
                className="bg-[var(--bg-surface)] border border-[var(--border)] rounded-full px-4 py-1.5 text-xs text-[var(--text-secondary)] focus:border-[var(--gold-border)] focus:outline-none transition-colors cursor-pointer appearance-none pr-8"
                style={{ backgroundImage: 'url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' width=\'12\' height=\'12\' fill=\'%23888\' viewBox=\'0 0 16 16\'%3E%3Cpath d=\'M8 11L3 6h10z\'/%3E%3C/svg%3E")', backgroundRepeat: 'no-repeat', backgroundPosition: 'right 10px center' }}
              >
                <option value="">Any</option>
                {glassTypes.map((gt) => (
                  <option key={gt} value={gt}>{gt}</option>
                ))}
              </select>
            </div>
          )}

          {/* Sort dropdown */}
          <div className="flex items-center gap-1.5">
            <span className="text-xs text-[var(--text-muted)] mr-1">Sort:</span>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="bg-[var(--bg-surface)] border border-[var(--border)] rounded-full px-4 py-1.5 text-xs text-[var(--text-secondary)] focus:border-[var(--gold-border)] focus:outline-none transition-colors cursor-pointer appearance-none pr-8"
              style={{ backgroundImage: 'url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' width=\'12\' height=\'12\' fill=\'%23888\' viewBox=\'0 0 16 16\'%3E%3Cpath d=\'M8 11L3 6h10z\'/%3E%3C/svg%3E")', backgroundRepeat: 'no-repeat', backgroundPosition: 'right 10px center' }}
            >
              {SORT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>

          {/* Clear all filters */}
          {extraFilterCount > 0 && (
            <button
              onClick={() => { setSpirit(null); setGlassType(null); setSortBy('name'); }}
              className="px-3 py-1.5 text-xs text-[var(--text-muted)] hover:text-[var(--gold)] transition-colors cursor-pointer"
            >
              Clear filters
            </button>
          )}
        </div>
      )}

      {/* Spacer when filters row is hidden */}
      {!showFilters && <div className="mb-5" />}

      {loading && offset === 0 && (
        <p className="text-[var(--text-muted)] text-center py-20">Loading...</p>
      )}
      {error && <p className="text-red-400 text-center py-20">{error}</p>}

      {!loading && !error && allRecipes.length === 0 && (
        <div className="text-center py-24">
          <h2 className="text-2xl text-[var(--text-muted)] mb-3">No cocktails found</h2>
          <p className="text-sm text-[var(--text-muted)]">
            {makeable
              ? 'Try adding more bottles to your inventory'
              : 'Try adjusting your filters'}
          </p>
        </div>
      )}

      {/* Recipe grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {allRecipes.map((recipe) => (
          <Link
            key={recipe.id}
            to={`/recipes/${recipe.slug}`}
            className="group relative rounded-2xl overflow-hidden cursor-pointer border border-[var(--border-subtle)] hover:border-[var(--gold-border)] transition-all duration-300"
            style={{ aspectRatio: '3/4' }}
          >
            {/* Full-bleed image */}
            <DrinkImage drink={recipe} className="absolute inset-0 w-full h-full object-cover transition-transform duration-500 group-hover:scale-105" />
            {/* Gradient overlay */}
            <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/30 to-transparent" />

            {/* Favorite star */}
            <button
              aria-label={`Favorite ${recipe.name}`} aria-pressed={recipe.is_favorite}
              onClick={(e) => toggleFavorite(e, recipe.id)}
              className={`absolute top-3 right-3 z-10 size-11 bg-black/65 rounded-full text-xl transition-all duration-200 cursor-pointer ${
                recipe.is_favorite ? 'text-[var(--gold)] drop-shadow-lg' : 'text-white/85 hover:text-white/70'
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
                  <span className="text-xs text-white/85">{recipe.glass_type}</span>
                )}
                <span className="text-xs text-white/85 ml-auto">
                  {recipe.ingredient_count} ingredients
                </span>
              </div>
            </div>
          </Link>
        ))}
      </div>

      {/* Load More */}
      {allRecipes.length < total && (
        <div className="flex justify-center mt-10">
          <button
            onClick={() => setPage({ key, offset: allRecipes.length })}
            disabled={loading}
            className="px-8 py-3 border border-[var(--border)] text-[var(--text-muted)] hover:border-[var(--gold-border)] hover:text-[var(--gold)] rounded-full text-sm transition-all duration-200 cursor-pointer disabled:opacity-50"
          >
            {loading ? 'Loading...' : `Load More (${total - allRecipes.length} remaining)`}
          </button>
        </div>
      )}
    </div>
  );
}
