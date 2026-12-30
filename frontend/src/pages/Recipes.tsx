import DrinkSearch from '../components/DrinkSearch';
import Favorite from '../components/Favorite';
import Glass from '../components/Glass';
import { useBrowse, useListPosition } from '../hooks/useBrowse';
import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import type { Recipe, SpiritFamily } from '../types';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';

const CATEGORIES = ['all', 'classic', 'modern', 'tiki', 'shot'];
const SORT_OPTIONS = [
  { value: 'name', label: 'A\u2013Z' },
  { value: 'newest', label: 'Newest' },
  { value: 'most_made', label: 'Most Made' },
  { value: 'fewest_ingredients', label: 'Simplest' },
];
const PAGE_SIZE = 60;

export default function Recipes() {
  const { search, flavor, clearFilters, category, setCategory, favOnly, gallery, setGallery, makeable, setMakeable,
    spirit, setSpirit, glassType, setGlassType, sortBy, setSortBy, showFilters, setShowFilters } = useBrowse();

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
  if (flavor) params.set('flavor', flavor);
  if (search) params.set('search', search);
  if (category !== 'all') params.set('category', category);
  if (favOnly) params.set('is_favorite', 'true');
  if (makeable) {
    params.set('makeable', 'true');
    params.set('strict', 'true');
  }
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
    const load = () => api.get<{ recipes: Recipe[]; total: number }>(path).then(data => {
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
    // Coalesce keystrokes without delaying the initial catalogue or pagination.
    const timer = search && !offset ? window.setTimeout(load, 160) : undefined;
    if (timer === undefined) void load();
    return () => { current = false; window.clearTimeout(timer); };
  }, [key, offset, page, search]);

  useListPosition('recipes', !loading, allRecipes.length, !error && allRecipes.length < total
    ? () => setPage({ key, offset: allRecipes.length }) : undefined);
  const spiritFamilies = spiritData?.spirit_families || [];
  const glassTypes = glassData?.glass_types || [];

  // Count active "extra" filters for badge
  const extraFilterCount =
    (spirit ? 1 : 0) + (glassType ? 1 : 0) + (sortBy !== 'name' ? 1 : 0) +
    (category !== 'all' && category !== 'mocktail' ? 1 : 0);

  function updateFavorite(updated: Recipe) {
    setResult(prev => {
      const remove = favOnly && !updated.is_favorite && prev.recipes.some(r => r.id === updated.id);
      return { ...prev, total: prev.total - Number(remove),
        recipes: remove ? prev.recipes.filter(r => r.id !== updated.id)
          : prev.recipes.map(r => r.id === updated.id ? updated : r) };
    });
  }

  return (
    <div className="bar-catalog">
      <div className="index-banner">
        <span className="bar-label">Recipe collection</span>
        <h1>Drink index</h1>
        <p>{loading ? 'Finding drinks…' : total + (total === 1 ? ' matching drink' : ' matching drinks')}</p>
      </div>

      <DrinkSearch />
      <div className="catalog-actions">
        <button aria-pressed={gallery} onClick={() => setGallery(!gallery)}>Gallery</button>
        <button aria-pressed={makeable} onClick={() => setMakeable(!makeable)}>Can Make</button>
        <button aria-expanded={showFilters} onClick={() => setShowFilters(!showFilters)}>
          Filters{extraFilterCount > 0 && ' (' + extraFilterCount + ')'}
        </button>
        {(search || flavor || favOnly || category !== 'all' || makeable || extraFilterCount > 0) &&
          <button onClick={clearFilters}>Clear filters</button>}
      </div>

      {/* Row 2: Expanded filters */}
      {showFilters && (
        <div className="flex flex-wrap items-center gap-3 mb-3 pb-5 border-b border-[var(--border-subtle)]">
          <div className="bar-filters" aria-label="Category">
            {CATEGORIES.map(c => <button className="capitalize" key={c} aria-pressed={category === c}
              onClick={() => setCategory(c)}>{c}</button>)}
          </div>
          {/* Spirit pills */}
          {spiritFamilies.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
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
                aria-label="Glass type" value={glassType || ''}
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
              aria-label="Sort recipes" value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="bg-[var(--bg-surface)] border border-[var(--border)] rounded-full px-4 py-1.5 text-xs text-[var(--text-secondary)] focus:border-[var(--gold-border)] focus:outline-none transition-colors cursor-pointer appearance-none pr-8"
              style={{ backgroundImage: 'url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' width=\'12\' height=\'12\' fill=\'%23888\' viewBox=\'0 0 16 16\'%3E%3Cpath d=\'M8 11L3 6h10z\'/%3E%3C/svg%3E")', backgroundRepeat: 'no-repeat', backgroundPosition: 'right 10px center' }}
            >
              {SORT_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>


        </div>
      )}

      {/* Spacer when filters row is hidden */}
      {!showFilters && <div className="mb-5" />}

      {loading && offset === 0 && (
        <p className="text-[var(--text-muted)] text-center py-20">Loading...</p>
      )}
      {error && <p role="alert" className="text-red-300 py-6">{error}
        <button className="bar-link" onClick={() => setPage({ key, offset })}>Reload recipes</button>
      </p>}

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

      <div className={gallery ? "recipe-gallery" : "recipe-rows"}>
      {allRecipes.map(recipe => (
        <div className="bar-row" key={recipe.id}>
          <Link className="drink-link" id={'recipe-' + recipe.id}
            to={'/recipes/' + recipe.slug} state={{ from: 'Recipes' }}>
            <Glass drink={recipe} className="row-art" />
            <span className="min-w-0">
              <span className="bar-name">{recipe.name}</span>
              <small className="capitalize">{recipe.flavors.slice(0, 3).join(' · ') || [recipe.category, recipe.glass_type].filter(Boolean).join(' · ')}</small>
            </span>
          </Link>
          <Favorite recipe={recipe} onSave={updateFavorite} />
        </div>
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
