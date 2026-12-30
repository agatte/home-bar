import { useShopping } from '../hooks/useShopping';
import { useState } from 'react';
import type { ShoppingListItem } from '../types';

interface ShoppingListPanelProps {
  items: ShoppingListItem[];
  loading: boolean;
}

export default function ShoppingListPanel({ items, loading }: ShoppingListPanelProps) {
  const [expanded, setExpanded] = useState<number | null>(null);

  const saved = useShopping();
  const picks = <div className="shopping-picks">
    <h3>Saved ingredients</h3>
    {saved.error ? <button className="bar-link" onClick={saved.refetch}>List unavailable · Retry</button>
      : !saved.loading && !saved.items.length && <p>Save ingredients from a recipe to collect them here.</p>}
    {saved.items.map(item => <div key={item.id} className="flex justify-between items-center gap-3">
      <span>{item.name}</span>
      <button className="bar-link" disabled={saved.busy} onClick={() => saved.change(item.id, false)}
        aria-label={'Check off ' + item.name}>Got it ✓</button>
    </div>)}
    {saved.failure && <p role="alert">Couldn’t update the list. Try again.</p>}
  </div>;

  if (loading) return <p className="text-[var(--text-muted)] text-center py-16">Loading...</p>;
  if (items.length === 0) return (
    <div>{picks}
      <h2 className="text-2xl text-[var(--text-muted)] mb-2">No single-item suggestions</h2>
      <p className="text-sm text-[var(--text-muted)]">No recipes are one ingredient away right now.</p>
    </div>
  );

  return (
    <div>
      {picks}
      <p className="text-sm text-[var(--text-muted)] mb-6">
        Ranked by how many drinks need only this ingredient. Counts assume enough for one serving of each drink considered separately.
      </p>
      <div className="space-y-3">
        {items.map((item, idx) => (
          <div key={item.ingredient_id}
            className="glass-card overflow-hidden transition-all duration-200 hover:border-[var(--gold-border)]">
            <button
              onClick={() => setExpanded(expanded === item.ingredient_id ? null : item.ingredient_id)}
              className="w-full flex items-center justify-between p-5 text-left cursor-pointer"
            >
              <div className="flex items-center gap-4">
                <span className="text-lg font-mono text-[var(--text-muted)] w-7">{idx + 1}</span>
                <div>
                  <span className="text-sm font-medium text-[var(--text-primary)]">{item.ingredient_name}</span>
                  <span className="text-xs text-[var(--text-muted)] ml-3 capitalize">{item.ingredient_category}</span>
                </div>
              </div>
              <span className="text-xs font-mono px-3 py-1 bg-[var(--gold-dim)] text-[var(--gold)] rounded-full border border-[var(--gold-border)]">
                +{item.unlocks_count} recipe{item.unlocks_count !== 1 ? 's' : ''}
              </span>
            </button>
            {expanded === item.ingredient_id && (
              <div className="px-5 pb-5 pt-0 border-t border-[var(--border-subtle)]">
                <p className="text-xs text-[var(--text-muted)] mt-4 mb-3">Almost ready with this ingredient</p>
                <button className="bar-link" disabled={saved.loading || saved.busy || !!saved.error}
                  aria-pressed={saved.items.some(i => i.id === item.ingredient_id)}
                  onClick={() => saved.change(item.ingredient_id, !saved.items.some(i => i.id === item.ingredient_id))}>
                  {saved.items.some(i => i.id === item.ingredient_id) ? '✓ Saved' : '+ Save ingredient'}
                </button>
                <div className="flex flex-wrap gap-2">
                  {item.unlocked_recipes.map((name) => (
                    <span key={name} className="text-xs px-2.5 py-1 bg-[var(--bg-base)] text-[var(--text-secondary)] rounded-lg border border-[var(--border-subtle)]">
                      {name}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
