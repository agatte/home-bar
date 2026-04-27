import { useState } from 'react';
import type { Bottle } from '../types';
import { useApi } from '../hooks/useApi';
import BottleCard from '../components/BottleCard';
import IngredientPicker from '../components/IngredientPicker';

type SortKey = 'name' | 'current_amount_pct' | 'ingredient_name';

export default function Inventory() {
  const { data, loading, error, refetch } = useApi<{ bottles: Bottle[]; count: number }>('/api/bottles/');
  const [showAdd, setShowAdd] = useState(false);
  const [sortBy, setSortBy] = useState<SortKey>('name');
  const [search, setSearch] = useState('');
  const [showLowOnly, setShowLowOnly] = useState(false);

  const bottles = data?.bottles || [];

  const filtered = bottles
    .filter((b) => {
      if (search && !b.name.toLowerCase().includes(search.toLowerCase())) return false;
      if (showLowOnly && b.current_amount_pct > b.low_stock_threshold) return false;
      return true;
    })
    .sort((a, b) => {
      if (sortBy === 'name') return a.name.localeCompare(b.name);
      if (sortBy === 'current_amount_pct') return a.current_amount_pct - b.current_amount_pct;
      return (a.ingredient_name || '').localeCompare(b.ingredient_name || '');
    });

  const lowCount = bottles.filter((b) => b.current_amount_pct <= b.low_stock_threshold).length;

  return (
    <div>
      <div className="flex items-end justify-between mb-10">
        <div>
          <h1 className="text-4xl text-[var(--text-primary)] mb-2">My Bar</h1>
          <p className="text-[var(--text-muted)]">
            {bottles.length} bottle{bottles.length !== 1 ? 's' : ''}
            {lowCount > 0 && <span className="text-red-400 ml-2">&middot; {lowCount} running low</span>}
          </p>
        </div>
        <button
          onClick={() => setShowAdd(true)}
          className="px-6 py-3 bg-[var(--gold-dim)] border border-[var(--gold-border)] text-[var(--gold)] hover:bg-[var(--gold)] hover:text-black text-sm font-medium rounded-full transition-all duration-300 cursor-pointer"
        >
          + Add Bottle
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3 mb-8">
        <input
          type="text"
          placeholder="Search bottles..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="bg-[var(--bg-surface)] border border-[var(--border)] rounded-full px-5 py-2.5 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none transition-colors w-64"
        />
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as SortKey)}
          className="bg-[var(--bg-surface)] border border-[var(--border)] rounded-full px-4 py-2.5 text-sm text-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none cursor-pointer"
        >
          <option value="name">Sort: Name</option>
          <option value="current_amount_pct">Sort: Stock</option>
          <option value="ingredient_name">Sort: Type</option>
        </select>
        <button
          onClick={() => setShowLowOnly(!showLowOnly)}
          className={`px-4 py-2.5 text-xs rounded-full border transition-all duration-200 cursor-pointer ${
            showLowOnly
              ? 'bg-[var(--danger-dim)] border-red-500/30 text-red-400'
              : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
          }`}
        >
          Low Stock
        </button>
      </div>

      {loading && <p className="text-[var(--text-muted)] text-center py-20">Loading...</p>}
      {error && <p className="text-red-400 text-center py-20">{error}</p>}

      {!loading && filtered.length === 0 && (
        <div className="text-center py-24">
          <h2 className="text-2xl text-[var(--text-muted)] mb-3">
            {bottles.length === 0 ? 'Your bar is empty' : 'No bottles match'}
          </h2>
          {bottles.length === 0 && (
            <button onClick={() => setShowAdd(true)} className="text-[var(--gold)] hover:text-[var(--gold-hover)] text-sm cursor-pointer transition-colors">
              Add your first bottle
            </button>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {filtered.map((bottle) => (
          <div key={bottle.id} id={`bottle-${bottle.id}`} className="rounded-xl">
            <BottleCard bottle={bottle} onUpdate={refetch} />
          </div>
        ))}
      </div>

      <IngredientPicker
        open={showAdd}
        bottles={bottles}
        onClose={() => setShowAdd(false)}
        onCreated={refetch}
      />
    </div>
  );
}
