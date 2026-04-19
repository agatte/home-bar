import { useEffect, useRef, useState } from 'react';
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
  const [ingredientName, setIngredientName] = useState('');
  const [ingOverride, setIngOverride] = useState('');
  const [showIngDropdown, setShowIngDropdown] = useState(false);
  const [dropdownAutoOpened, setDropdownAutoOpened] = useState(false);
  const [brand, setBrand] = useState('');
  const [volumeMl, setVolumeMl] = useState(750);
  const [cost, setCost] = useState('');
  const [notes, setNotes] = useState('');
  const [barcode, setBarcode] = useState('');
  const [showBarcode, setShowBarcode] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState('');
  const [ingredients, setIngredients] = useState<Ingredient[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const autoMatchRef = useRef<ReturnType<typeof setTimeout>>(undefined);

  useEffect(() => {
    if (!open) return;
    api.get<{ ingredients: Ingredient[] }>('/api/ingredients/').then((d) => setIngredients(d.ingredients));
  }, [open]);

  // Auto-match ingredient as user types bottle name
  useEffect(() => {
    if (autoMatchRef.current) clearTimeout(autoMatchRef.current);
    if (!name.trim() || ingOverride) return;

    autoMatchRef.current = setTimeout(() => {
      const match = findBestMatch(name, ingredients);
      if (match) {
        const hasChildren = ingredients.some((i) => i.parent_id === match.id);
        if (hasChildren) {
          // Parent with subtypes (e.g., "Rum" has Light Rum, Dark Rum, etc.)
          // Show it but auto-open dropdown filtered to subtypes
          setIngredientId(match.id);
          setIngredientName(match.name);
          setShowIngDropdown(true);
          setDropdownAutoOpened(true);
          setIngOverride('');
        } else {
          setIngredientId(match.id);
          setIngredientName(match.name);
        }
      }
    }, 300);
  }, [name, ingredients, ingOverride]);

  const findBestMatch = (query: string, ings: Ingredient[]): Ingredient | null => {
    const q = query.toLowerCase().trim();
    if (!q) return null;

    // 1. Exact name match (e.g., "Maker's Mark" → Maker's Mark ingredient)
    const exact = ings.find((i) => i.name.toLowerCase() === q);
    if (exact) return exact;

    // 2. Name starts with query or query starts with ingredient name
    const startsWith = ings.find(
      (i) => i.name.toLowerCase().startsWith(q) || q.startsWith(i.name.toLowerCase())
    );
    if (startsWith) return startsWith;

    // 3. Score ingredients by how many query words they match — prefer most matches
    const words = q.split(/\s+/).filter((w) => w.length >= 3);
    if (words.length > 0) {
      const scored = ings
        .map((i) => {
          const iName = i.name.toLowerCase();
          const matchCount = words.filter((w) => iName.includes(w)).length;
          return { ing: i, matchCount };
        })
        .filter((s) => s.matchCount > 0);
      if (scored.length > 0) {
        scored.sort((a, b) => b.matchCount - a.matchCount || a.ing.name.length - b.ing.name.length);
        return scored[0].ing;
      }
    }

    // 4. Ingredient name appears anywhere in the query
    const containsMatch = ings
      .filter((i) => q.includes(i.name.toLowerCase()) && i.name.length > 2)
      .sort((a, b) => b.name.length - a.name.length);
    if (containsMatch.length > 0) return containsMatch[0];

    return null;
  };

  const handleNameKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Tab' && showIngDropdown && filteredIngs.length > 0) {
      e.preventDefault();
      handleIngOverride(filteredIngs[0]);
    }
  };

  const handleIngOverride = (ing: Ingredient) => {
    setIngredientId(ing.id);
    setIngredientName(ing.name);
    setIngOverride(ing.name);
    setShowIngDropdown(false);
    setDropdownAutoOpened(false);
  };

  const ingSearchText = ingOverride || '';
  const matchedParent = showIngDropdown && !ingSearchText && ingredientId
    ? ingredients.find((i) => i.id === ingredientId) ?? null
    : null;
  const parentChildren = matchedParent
    ? ingredients.filter((i) => i.parent_id === ingredientId)
    : [];
  // Include the parent itself as a selectable option alongside its children
  const parentWithChildren = matchedParent && parentChildren.length > 0
    ? [matchedParent, ...parentChildren]
    : [];
  const filteredIngs = showIngDropdown && ingSearchText
    ? ingredients.filter((i) => i.name.toLowerCase().includes(ingSearchText.toLowerCase()))
    : showIngDropdown && parentWithChildren.length > 0
    ? parentWithChildren
    : showIngDropdown
    ? ingredients.filter((i) => !i.parent_id || i.category !== 'other').slice(0, 30)
    : [];

  const handleScan = async () => {
    if (!barcode.trim()) return;
    setScanning(true);
    setScanError('');
    try {
      const result = await api.post<{ name: string; brand: string | null; volume_ml: number; suggested_ingredient_id: number | null }>('/api/bottles/scan', { barcode: barcode.trim() });
      setName(result.name);
      if (result.brand) setBrand(result.brand);
      setVolumeMl(result.volume_ml);
      if (result.suggested_ingredient_id) {
        setIngredientId(result.suggested_ingredient_id);
        const ing = ingredients.find((i) => i.id === result.suggested_ingredient_id);
        if (ing) setIngredientName(ing.name);
      }
    } catch {
      setScanError('Product not found — enter details manually');
    } finally {
      setScanning(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !ingredientId) {
      setError(!name.trim() ? 'Enter a bottle name' : 'Select an ingredient type (click the matched type below the name to change it)');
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
        notes: notes.trim() || null,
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
    setIngredientName('');
    setIngOverride('');
    setShowIngDropdown(false);
    setDropdownAutoOpened(false);
    setBrand('');
    setVolumeMl(750);
    setCost('');
    setNotes('');
    setBarcode('');
    setShowBarcode(false);
    setError('');
    setScanError('');
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60" onClick={onClose}>
      <div className="bg-[var(--bg-surface)] rounded-xl p-6 w-full max-w-md border border-[var(--border)] shadow-2xl max-h-[90vh] overflow-y-auto" onClick={(e) => e.stopPropagation()}>
        <h2 className="text-lg font-semibold text-[var(--text-primary)] mb-4">Add Bottle</h2>

        <form onSubmit={handleSubmit} className="space-y-3">
          {/* Bottle name — primary input */}
          <div>
            <input
              type="text"
              placeholder="Type of spirit (e.g., Bourbon, Vodka, Triple Sec)"
              value={name}
              onChange={(e) => { setName(e.target.value); setIngOverride(''); }}
              onKeyDown={handleNameKeyDown}
              className="w-full bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-3 py-2.5 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none transition-colors"
              autoFocus
            />

            {/* Auto-matched ingredient display */}
            {ingredientId && (
              <div className="flex items-center gap-2 mt-1.5">
                <span className="text-xs text-slate-500">Type:</span>
                <span className="text-xs text-[var(--accent)] font-medium">{ingredientName}</span>
                {showIngDropdown && parentWithChildren.length > 0 ? (
                  <span className="text-xs text-slate-500">— pick a specific type below</span>
                ) : (
                  <button
                    type="button"
                    onClick={() => { setShowIngDropdown(!showIngDropdown); setDropdownAutoOpened(false); }}
                    className="text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] underline underline-offset-2 cursor-pointer"
                  >
                    change
                  </button>
                )}
              </div>
            )}
            {!ingredientId && name.trim() && (
              <div className="flex items-center gap-2 mt-1.5">
                <span className="text-xs text-slate-500">No auto-match —</span>
                <button
                  type="button"
                  onClick={() => { setShowIngDropdown(true); setDropdownAutoOpened(false); }}
                  className="text-xs text-[var(--accent)] hover:text-amber-500 underline underline-offset-2 cursor-pointer"
                >
                  select type manually
                </button>
              </div>
            )}

            {/* Ingredient override dropdown */}
            {showIngDropdown && (
              <div className="mt-1">
                <input
                  type="text"
                  placeholder="Search types (bourbon, vodka, liqueur...)"
                  value={ingOverride}
                  onChange={(e) => setIngOverride(e.target.value)}
                  className="w-full bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-3 py-1.5 text-xs text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none transition-colors"
                  autoFocus={!dropdownAutoOpened}
                />
                <div className="mt-1 max-h-36 overflow-y-auto bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg">
                  {filteredIngs.slice(0, 25).map((ing) => (
                    <button
                      key={ing.id}
                      type="button"
                      onClick={() => handleIngOverride(ing)}
                      className={`w-full text-left px-3 py-1.5 text-xs hover:bg-stone-800 cursor-pointer ${ingredientId === ing.id ? 'text-amber-400' : 'text-slate-300'}`}
                    >
                      {ing.name}
                      <span className="text-stone-600 ml-2">{ing.category}</span>
                    </button>
                  ))}
                  {filteredIngs.length === 0 && (
                    <p className="px-3 py-2 text-xs text-slate-500">No matches</p>
                  )}
                </div>
              </div>
            )}
          </div>

          <input
            type="text"
            placeholder="Brand (optional)"
            value={brand}
            onChange={(e) => setBrand(e.target.value)}
            className="w-full bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-3 py-2 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none transition-colors"
          />

          <div className="flex gap-3">
            <input
              type="number"
              placeholder="Volume (ml)"
              value={volumeMl}
              onChange={(e) => setVolumeMl(parseInt(e.target.value) || 750)}
              className="flex-1 bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-3 py-2 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none transition-colors"
            />
            <input
              type="text"
              placeholder="Cost ($)"
              value={cost}
              onChange={(e) => setCost(e.target.value)}
              className="flex-1 bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-3 py-2 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none transition-colors"
            />
          </div>

          <textarea
            placeholder="Tasting notes (optional) — e.g., sweeter than Maker's, good for Old Fashioneds"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            rows={2}
            className="w-full bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-3 py-2 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none transition-colors resize-none"
          />

          {/* Barcode — collapsible */}
          <div>
            {!showBarcode ? (
              <button
                type="button"
                onClick={() => setShowBarcode(true)}
                className="text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] underline underline-offset-2 cursor-pointer"
              >
                + Add barcode (UPC/EAN)
              </button>
            ) : (
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="UPC / EAN barcode"
                  value={barcode}
                  onChange={(e) => setBarcode(e.target.value)}
                  className="flex-1 bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-3 py-2 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none transition-colors"
                />
                <button
                  type="button"
                  onClick={handleScan}
                  disabled={scanning || !barcode.trim()}
                  className="px-3 py-2 bg-stone-800 hover:bg-stone-700 text-[var(--text-secondary)] text-sm rounded-lg disabled:opacity-50 transition-colors cursor-pointer"
                >
                  {scanning ? '...' : 'Lookup'}
                </button>
              </div>
            )}
            {scanError && <p className="text-[var(--accent)] text-xs mt-1">{scanError}</p>}
          </div>

          {error && <p className="text-red-400 text-sm">{error}</p>}

          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={() => { resetForm(); onClose(); }}
              className="flex-1 px-3 py-2 bg-stone-800 hover:bg-stone-700 text-[var(--text-secondary)] text-sm rounded-lg transition-colors cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="flex-1 px-3 py-2 bg-[var(--accent)] hover:bg-amber-600 text-white text-sm font-medium rounded-lg disabled:opacity-50 transition-colors cursor-pointer"
            >
              {submitting ? 'Adding...' : 'Add Bottle'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
