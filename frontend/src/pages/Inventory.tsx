import { useState } from 'react';
import type { Bottle } from '../types';
import { useApi } from '../hooks/useApi';
import BottleCard from '../components/BottleCard';
import AddBottleModal from '../components/AddBottleModal';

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
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Inventory</h1>
          <p className="text-sm text-slate-400">
            {bottles.length} bottle{bottles.length !== 1 ? 's' : ''}
            {lowCount > 0 && <span className="text-red-400 ml-2">({lowCount} low stock)</span>}
          </p>
        </div>
        <button
          onClick={() => setShowAdd(true)}
          className="px-4 py-2 bg-amber-600 hover:bg-amber-500 text-white text-sm font-medium rounded-lg transition-colors"
        >
          + Add Bottle
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-4">
        <input
          type="text"
          placeholder="Search bottles..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="bg-slate-800 border border-slate-700 rounded-md px-3 py-1.5 text-sm text-slate-200 placeholder-slate-500 focus:border-amber-500 focus:outline-none w-64"
        />
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as SortKey)}
          className="bg-slate-800 border border-slate-700 rounded-md px-3 py-1.5 text-sm text-slate-200 focus:border-amber-500 focus:outline-none"
        >
          <option value="name">Sort: Name</option>
          <option value="current_amount_pct">Sort: Stock Level</option>
          <option value="ingredient_name">Sort: Type</option>
        </select>
        <button
          onClick={() => setShowLowOnly(!showLowOnly)}
          className={`px-3 py-1.5 text-sm rounded-md border transition-colors ${
            showLowOnly
              ? 'bg-red-500/20 border-red-500/50 text-red-300'
              : 'bg-slate-800 border-slate-700 text-slate-400 hover:text-slate-200'
          }`}
        >
          Low Stock Only
        </button>
      </div>

      {loading && <p className="text-slate-500 text-center py-12">Loading inventory...</p>}
      {error && <p className="text-red-400 text-center py-12">{error}</p>}

      {!loading && filtered.length === 0 && (
        <div className="text-center py-16">
          <p className="text-slate-500 mb-2">
            {bottles.length === 0 ? 'No bottles yet' : 'No bottles match your filters'}
          </p>
          {bottles.length === 0 && (
            <button
              onClick={() => setShowAdd(true)}
              className="text-amber-400 hover:text-amber-300 text-sm"
            >
              Add your first bottle
            </button>
          )}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
        {filtered.map((bottle) => (
          <BottleCard key={bottle.id} bottle={bottle} onUpdate={refetch} />
        ))}
      </div>

      <AddBottleModal open={showAdd} onClose={() => setShowAdd(false)} onCreated={refetch} />
    </div>
  );
}
