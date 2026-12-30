import { Link } from 'react-router-dom';
import type { RecipeSuggestion, ShoppingListItem } from '../types';
import { useApi } from '../hooks/useApi';
import { useBrowse, useListPosition } from '../hooks/useBrowse';
import SuggestionCard from '../components/SuggestionCard';
import ShoppingListPanel from '../components/ShoppingListPanel';
import ServiceSummary from '../components/ServiceSummary';
import Glass from '../components/Glass';
import DrinkSearch from '../components/DrinkSearch';
import Icon from '../components/Icon';

function choose(items: RecipeSuggestion[]) {
  return items[Math.floor(Math.random() * items.length)].recipe.id;
}

export default function WhatCanIMake() {
  const { search, flavor, favOnly, category, clearFilters, missing, setMissing, shopping, setShopping, pick, setPick } = useBrowse();
  const suggestions = useApi<{ suggestions: RecipeSuggestion[] }>('/api/suggestions?max_missing=2');
  const daily = useApi<{ id: number }>('/api/suggestions/cocktail-of-the-day');
  const shop = useApi<{ items: ShoppingListItem[] }>(shopping ? '/api/suggestions/shopping-list' : '');
  const terms = search.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const matches = (suggestions.data?.suggestions ?? []).filter(s => {
    const fields = [s.recipe.name, ...s.ingredient_names, ...s.recipe.flavors];
    return (!favOnly || s.recipe.is_favorite) &&
      (category !== 'mocktail' || s.recipe.category === 'mocktail') &&
      (!flavor || s.recipe.flavors.includes(flavor)) &&
      (missing === null || (s.truly_missing_count === missing && !s.rare_required_count &&
        !s.ignored_required_count && !s.missing_ingredients.some(i => i.has_substitute))) &&
      terms.every(term => fields.some(name => name.toLowerCase().includes(term)));
  });
  const ready = matches.filter(s => !s.missing_ingredients.length && !s.rare_required_count && !s.ignored_required_count);
  const related = ready.find(s => !s.recipe.is_favorite && s.shared_flavors.length);
  const today = ready.find(s => s.recipe.id === daily.data?.id);
  const selected = matches.find(s => s.recipe.id === pick) ?? related ?? today ?? matches[0];
  const featured = selected?.recipe;
  const review = selected && (selected.rare_required_count || selected.ignored_required_count ||
    selected.missing_ingredients.some(i => i.has_substitute));
  const reason = !selected ? '' : selected.truly_missing_count ? selected.truly_missing_count + ' short'
    : review ? 'Review ingredients' : featured.is_favorite ? 'A favorite · Ready'
    : selected.shared_flavors.length ? selected.shared_flavors[0] + ' like your favorites · Ready'
    : today === selected ? 'Today’s pick · Ready' : 'Ready to make';
  const alternatives = matches.filter(s => s.recipe.id !== featured?.id);
  const request = shopping ? shop : suggestions;
  useListPosition('discover', !request.loading && !daily.loading, matches.length);

  return (
    <div className="discover">
      {featured ? <section className="bar-hero">
        <div className="bar-label">✦ {reason}</div>
        <h1>{featured.name}</h1>
        <p>{featured.flavors.slice(0, 3).join(' · ') || featured.glass_type || featured.category}</p>
        <Glass drink={featured} className="feature-art" featured />
        <div className="hero-actions">
          <Link className="bar-btn primary" id="featured" to={'/recipes/' + featured.slug} state={{ from: 'Discover' }}>View recipe →</Link>
          <button className="bar-btn" disabled={!alternatives.length}
            onClick={() => setPick(choose(alternatives))}>
            <Icon name="mix" /> Surprise me
          </button>
        </div>
      </section> : <h1 className="text-4xl">Discover</h1>}
      <div className="bar-split">
        <ServiceSummary />
        <section className="min-w-0">
          <div className="flex justify-between items-center gap-2">
            <h2>{shopping ? 'Shopping list' : 'Drink index'}</h2>
            <Link className="bar-link" to="/recipes">All recipes ›</Link>
          </div>
          {!shopping && <>
            <DrinkSearch />
            <div className="bar-filters">
              {['All matches', 'Can make', 'One short', 'Two short'].map((label, i) => {
                const value = i === 0 ? null : i - 1;
                return <button key={label} aria-pressed={missing === value} onClick={() => setMissing(value)}>{label}</button>;
              })}
            </div>
          </>}
          <button className="bar-link" onClick={() => setShopping(!shopping)}>
            {shopping ? '← Drink index' : 'Shopping list →'}
          </button>
          {request.error ? <p role="alert">Couldn’t load this list. <button className="bar-link" onClick={request.refetch}>Retry</button></p>
            : shopping ? <ShoppingListPanel items={shop.data?.items ?? []} loading={shop.loading} />
            : suggestions.loading ? <p>Checking your bar…</p>
            : matches.length ? matches.map(s => <SuggestionCard key={s.recipe.id} suggestion={s} onSave={suggestions.refetch} />)
            : <p role="status">No matches within two ingredients. {terms.length || flavor || favOnly || category === 'mocktail' || missing !== null ?
              <button className="bar-link" onClick={clearFilters}>Clear filters</button>
              : <Link className="bar-link" to="/inventory">Add stock in My Bar</Link>}</p>}
        </section>
      </div>
    </div>
  );
}
