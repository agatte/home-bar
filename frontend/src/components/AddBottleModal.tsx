import { useEffect, useState } from 'react';
import type { Ingredient } from '../types';
import api from '../lib/api';

interface AddBottleModalProps {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}

export default function AddBottleModal({ open, onClose, onCreated }: AddBottleModalProps) {
  const [name, setName] = useState('');
  const [ingredientId, setIngredientId] = useState<number | null>(null);
  const [brand, setBrand] = useState('');
  const [volumeMl, setVolumeMl] = useState(750);
  const [cost, setCost] = useState('');
  const [barcode, setBarcode] = useState('');
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState('');
  const [ingredients, setIngredients] = useState<Ingredient[]>([]);
  const [ingSearch, setIngSearch] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!open) return;
    api.get<{ ingredients: Ingredient[] }>('/api/ingredients/').then((d) => setIngredients(d.ingredients));
  }, [open]);

  const filteredIngs = ingSearch
    ? ingredients.filter((i) => i.name.toLowerCase().includes(ingSearch.toLowerCase()))
    : ingredients;

  const handleScan = async () => {
    if (!barcode.trim()) return;
    setScanning(true);
    setScanError('');
    try {
      const result = await api.post<{ name: string; brand: string | null; volume_ml: number; suggested_ingredient_id: number | null }>('/api/bottles/scan', { barcode: barcode.trim() });
      setName(result.name);
      if (result.brand) setBrand(result.brand);
      setVolumeMl(result.volume_ml);
      if (result.suggested_ingredient_id) setIngredientId(result.suggested_ingredient_id);
    } catch {
      setScanError('Product not found');
    } finally {
      setScanning(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !ingredientId) {
      setError('Name and ingredient are required');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      await api.post('/api/bottles/', {
        name: name.trim(),
        ingredient_id: ingredientId,
        brand: brand.trim() || null,
        volume_ml: volumeMl,
        cost: cost ? parseFloat(cost) : null,
        barcode: barcode.trim() || null,
        current_amount_pct: 100,
      });
      onCreated();
      resetForm();
      onClose();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const resetForm = () => {
    setName('');
    setIngredientId(null);
    setBrand('');
    setVolumeMl(750);
    setCost('');
    setBarcode('');
    setIngSearch('');
    setError('');
    setScanError('');
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60" onClick={onClose}>
      <div className="bg-slate-800 rounded-xl p-6 w-full max-w-md border border-slate-700 shadow-xl" onClick={(e) => e.stopPropagation()}>
        <h2 className="text-lg font-semibold text-slate-200 mb-4">Add Bottle</h2>

        {/* Barcode scan */}
        <div className="flex gap-2 mb-4">
          <input
            type="text"
            placeholder="Barcode (UPC/EAN)"
            value={barcode}
            onChange={(e) => setBarcode(e.target.value)}
            className="flex-1 bg-slate-900 border border-slate-600 rounded-md px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
          />
          <button
            onClick={handleScan}
            disabled={scanning}
            className="px-3 py-2 bg-amber-600 hover:bg-amber-500 text-white text-sm font-medium rounded-md disabled:opacity-50 transition-colors"
          >
            {scanning ? 'Scanning...' : 'Scan'}
          </button>
        </div>
        {scanError && <p className="text-red-400 text-xs mb-3">{scanError}</p>}

        <form onSubmit={handleSubmit} className="space-y-3">
          <input
            type="text"
            placeholder="Bottle name *"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full bg-slate-900 border border-slate-600 rounded-md px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
            required
          />

          {/* Ingredient selector */}
          <div>
            <input
              type="text"
              placeholder="Search ingredient type *"
              value={ingSearch}
              onChange={(e) => setIngSearch(e.target.value)}
              className="w-full bg-slate-900 border border-slate-600 rounded-md px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
            />
            {ingSearch && (
              <div className="mt-1 max-h-32 overflow-y-auto bg-slate-900 border border-slate-600 rounded-md">
                {filteredIngs.slice(0, 20).map((ing) => (
                  <button
                    key={ing.id}
                    type="button"
                    onClick={() => { setIngredientId(ing.id); setIngSearch(ing.name); }}
                    className={`w-full text-left px-3 py-1.5 text-sm hover:bg-slate-700 ${ingredientId === ing.id ? 'text-amber-400' : 'text-slate-300'}`}
                  >
                    {ing.name}
                    <span className="text-slate-500 ml-2 text-xs">{ing.category}</span>
                  </button>
                ))}
              </div>
            )}
            {ingredientId && !ingSearch && (
              <p className="text-xs text-amber-400 mt-1">
                Selected: {ingredients.find((i) => i.id === ingredientId)?.name}
              </p>
            )}
          </div>

          <input
            type="text"
            placeholder="Brand (optional)"
            value={brand}
            onChange={(e) => setBrand(e.target.value)}
            className="w-full bg-slate-900 border border-slate-600 rounded-md px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
          />

          <div className="flex gap-3">
            <input
              type="number"
              placeholder="Volume (ml)"
              value={volumeMl}
              onChange={(e) => setVolumeMl(parseInt(e.target.value) || 750)}
              className="flex-1 bg-slate-900 border border-slate-600 rounded-md px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
            />
            <input
              type="text"
              placeholder="Cost ($)"
              value={cost}
              onChange={(e) => setCost(e.target.value)}
              className="flex-1 bg-slate-900 border border-slate-600 rounded-md px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:border-amber-500 focus:outline-none"
            />
          </div>

          {error && <p className="text-red-400 text-sm">{error}</p>}

          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={() => { resetForm(); onClose(); }}
              className="flex-1 px-3 py-2 bg-slate-700 hover:bg-slate-600 text-slate-300 text-sm rounded-md transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="flex-1 px-3 py-2 bg-amber-600 hover:bg-amber-500 text-white text-sm font-medium rounded-md disabled:opacity-50 transition-colors"
            >
              {submitting ? 'Adding...' : 'Add Bottle'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
