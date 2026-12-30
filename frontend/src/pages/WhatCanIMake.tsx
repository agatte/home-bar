import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import type { RecipeSuggestion, ShoppingListItem } from '../types';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';
import SuggestionCard from '../components/SuggestionCard';
import ShoppingListPanel from '../components/ShoppingListPanel';
import CocktailOfTheDay from '../components/CocktailOfTheDay';

type Tab = 'suggestions' | 'shopping';

export default function WhatCanIMake() {
  const [maxMissing, setMaxMissing] = useState(0);
  const [tab, setTab] = useState<Tab>('suggestions');
  const navigate = useNavigate();

  const { data: sugData, loading: sugLoading, error: sugError } = useApi<{ suggestions: RecipeSuggestion[]; count: number }>(
    `/api/suggestions?max_missing=${maxMissing}`
  );
  const { data: shopData, loading: shopLoading, error: shopError } = useApi<{ items: ShoppingListItem[]; count: number }>(
    '/api/suggestions/shopping-list'
  );

  const suggestions = sugData?.suggestions || [];
  const shopItems = shopData?.items || [];
  const exactCount = suggestions.filter((s) => s.truly_missing_count === 0).length;

  const [message, setMessage] = useState('');
  const handleSurprise = async () => {
    try {
      const result = await api.get<RecipeSuggestion>('/api/suggestions/random');
      navigate(`/recipes/${result.recipe.slug}`);
    } catch (err) { setMessage(err instanceof Error ? err.message : 'Please try again.'); }
  };

  return (
    <div>
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-4xl text-[var(--text-primary)] mb-2">Discover</h1>
          <p className="text-[var(--text-muted)]">
            <span className="text-[var(--gold)] font-semibold">{exactCount}</span> cocktails you can make right now
          </p>
        </div>
        <button
          onClick={handleSurprise}
          className="px-6 py-3 bg-[var(--gold-dim)] border border-[var(--gold-border)] text-[var(--gold)] hover:bg-[var(--gold)] hover:text-black text-sm font-medium rounded-full transition-all duration-300 cursor-pointer"
        >
          Surprise Me
        </button>
      </div>

      {message && <p role="status" className="mb-4 text-amber-200">{message}</p>}
      {/* Cocktail of the Day */}
      <div className="mb-10">
        <CocktailOfTheDay variant="dark" />
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap items-center gap-3 sm:gap-6 mb-8 border-b border-[var(--border-subtle)]">
        {[
          { key: 'suggestions' as Tab, label: 'Suggestions' },
          { key: 'shopping' as Tab, label: 'Shopping List', count: shopItems.length },
        ].map(({ key, label, count }) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`pb-3 text-sm font-medium border-b-2 transition-all duration-200 cursor-pointer -mb-px ${
              tab === key
                ? 'border-[var(--gold)] text-[var(--gold)]'
                : 'border-transparent text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
            }`}
          >
            {label}
            {count != null && count > 0 && (
              <span className="ml-2 text-xs px-2 py-0.5 rounded-full bg-[var(--gold-dim)] text-[var(--gold)]">
                {count}
              </span>
            )}
          </button>
        ))}
      </div>

      {tab === 'suggestions' && sugError && <p role="alert">{sugError}</p>}
      {tab === 'shopping' && shopError && <p role="alert">{shopError}</p>}
      {tab === 'suggestions' && (
        <>
          {/* Tolerance */}
          <div className="flex flex-wrap gap-2 mb-8">
            {[
              { value: 0, label: 'Ready to make' },
              { value: 1, label: 'Missing 1' },
              { value: 2, label: 'Missing 2' },
            ].map(({ value, label }) => (
              <button
                key={value}
                onClick={() => setMaxMissing(value)}
                className={`px-4 py-2 text-xs rounded-full border transition-all duration-200 cursor-pointer ${
                  maxMissing === value
                    ? 'bg-[var(--success-dim)] border-emerald-500/30 text-emerald-400'
                    : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {sugLoading && <p className="text-[var(--text-muted)] text-center py-20">Analyzing your bar...</p>}

          {!sugError && !sugLoading && suggestions.length === 0 && (
            <div className="text-center py-24">
              <h2 className="text-2xl text-[var(--text-muted)] mb-3">No matches yet</h2>
              <p className="text-[var(--text-muted)] text-sm">Add bottles or try &quot;Missing 1&quot;</p>
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {suggestions.map((s) => (
              <SuggestionCard key={s.recipe.id} suggestion={s} />
            ))}
          </div>
        </>
      )}

      {tab === 'shopping' && !shopError && <ShoppingListPanel items={shopItems} loading={shopLoading} />}
    </div>
  );
}
