import { useEffect, useMemo, useState } from 'react';
import type { Bottle, Ingredient } from '../types';
import api from '../lib/api';

interface IngredientPickerProps {
  open: boolean;
  bottles: Bottle[];
  onClose: () => void;
  onCreated: () => void;
}

interface ScanResult {
  name: string;
  brand: string | null;
  volume_ml: number;
  suggested_ingredient_id: number | null;
}

export default function IngredientPicker({ open, bottles, onClose, onCreated }: IngredientPickerProps) {
  const [tree, setTree] = useState<Ingredient[]>([]);
  const [loading, setLoading] = useState(false);
  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const [search, setSearch] = useState('');
  const [adding, setAdding] = useState<Set<number>>(new Set());
  const [error, setError] = useState('');

  const [showBarcode, setShowBarcode] = useState(false);
  const [barcode, setBarcode] = useState('');
  const [scanning, setScanning] = useState(false);
  const [scanError, setScanError] = useState('');

  useEffect(() => {
    if (!open) return;
    setLoading(true);
    setError('');
    api.get<{ tree: Ingredient[] }>('/api/ingredients/tree?only_in_recipes=true')
      .then((d) => setTree(d.tree))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [open]);

  const inBarSet = useMemo(() => {
    const s = new Set<number>();
    for (const b of bottles) {
      if (b.is_active) s.add(b.ingredient_id);
    }
    return s;
  }, [bottles]);

  const inBarBottleByIngredient = useMemo(() => {
    const m = new Map<number, Bottle>();
    for (const b of bottles) {
      if (b.is_active && !m.has(b.ingredient_id)) m.set(b.ingredient_id, b);
    }
    return m;
  }, [bottles]);

  const inBarCount = (node: Ingredient): number => {
    let count = inBarSet.has(node.id) ? 1 : 0;
    for (const child of node.children || []) {
      count += inBarCount(child);
    }
    return count;
  };

  const matchesSearch = (node: Ingredient, q: string): boolean => {
    if (!q) return true;
    if (node.name.toLowerCase().includes(q)) return true;
    return (node.children || []).some((c) => matchesSearch(c, q));
  };

  const filteredTree = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return tree;
    const filterNode = (node: Ingredient): Ingredient | null => {
      const directHit = node.name.toLowerCase().includes(q);
      const filteredChildren = (node.children || [])
        .map(filterNode)
        .filter((c): c is Ingredient => c !== null);
      if (directHit || filteredChildren.length > 0) {
        return { ...node, children: filteredChildren };
      }
      return null;
    };
    return tree.map(filterNode).filter((n): n is Ingredient => n !== null);
  }, [tree, search]);

  // When searching, auto-expand all matching ancestors
  const isExpanded = (id: number) => {
    if (search.trim()) return true;
    return expanded.has(id);
  };

  const toggle = (id: number) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleAdd = async (ing: Ingredient, opts?: { brand?: string; volumeMl?: number; barcode?: string; name?: string }) => {
    if (adding.has(ing.id)) return;
    setAdding((prev) => new Set(prev).add(ing.id));
    setError('');
    try {
      await api.post('/api/bottles/', {
        name: opts?.name?.trim() || ing.name,
        ingredient_id: ing.id,
        brand: opts?.brand?.trim() || null,
        volume_ml: opts?.volumeMl ?? 750,
        barcode: opts?.barcode?.trim() || null,
        current_amount_pct: 100,
      });
      onCreated();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add bottle');
    } finally {
      setAdding((prev) => {
        const next = new Set(prev);
        next.delete(ing.id);
        return next;
      });
    }
  };

  const handleOpenBottle = (ingredientId: number) => {
    const bottle = inBarBottleByIngredient.get(ingredientId);
    if (!bottle) return;
    onClose();
    // Defer until modal is gone, then scroll the bottle card into view
    setTimeout(() => {
      const el = document.getElementById(`bottle-${bottle.id}`);
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'center' });
        el.classList.add('ring-2', 'ring-[var(--gold)]', 'transition-shadow');
        setTimeout(() => {
          el.classList.remove('ring-2', 'ring-[var(--gold)]', 'transition-shadow');
        }, 2000);
      }
    }, 100);
  };

  const handleScan = async () => {
    const code = barcode.trim();
    if (!code) return;
    setScanning(true);
    setScanError('');
    try {
      const result = await api.post<ScanResult>('/api/bottles/scan', { barcode: code });
      if (!result.suggested_ingredient_id) {
        setScanError('Found product but couldn\'t match a type — pick from menu below');
        return;
      }
      const findIng = (nodes: Ingredient[], id: number): Ingredient | null => {
        for (const n of nodes) {
          if (n.id === id) return n;
          const hit = findIng(n.children || [], id);
          if (hit) return hit;
        }
        return null;
      };
      const ing = findIng(tree, result.suggested_ingredient_id);
      if (!ing) {
        setScanError('Matched type isn\'t in the picker — pick from menu below');
        return;
      }
      await handleAdd(ing, {
        name: result.name,
        brand: result.brand || undefined,
        volumeMl: result.volume_ml,
        barcode: code,
      });
      setBarcode('');
      setShowBarcode(false);
    } catch {
      setScanError('Product not found — pick from menu below');
    } finally {
      setScanning(false);
    }
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4" onClick={onClose}>
      <div
        className="bg-[var(--bg-surface)] rounded-xl w-full max-w-lg border border-[var(--border)] shadow-2xl flex flex-col max-h-[90vh]"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="px-5 pt-5 pb-3 border-b border-[var(--border-subtle)]">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold text-[var(--text-primary)]">Add to My Bar</h2>
            <button
              onClick={onClose}
              className="text-[var(--text-muted)] hover:text-[var(--text-primary)] text-xl leading-none cursor-pointer w-7 h-7 flex items-center justify-center rounded-full hover:bg-stone-800"
              aria-label="Close"
            >
              ×
            </button>
          </div>
          <input
            type="text"
            placeholder="Search ingredients (rum, lemon, cointreau...)"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-3 py-2 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none transition-colors"
            autoFocus
          />

          {/* Barcode shortcut */}
          <div className="mt-2">
            {!showBarcode ? (
              <button
                type="button"
                onClick={() => setShowBarcode(true)}
                className="text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] underline underline-offset-2 cursor-pointer"
              >
                + Add by barcode
              </button>
            ) : (
              <div>
                <div className="flex gap-2">
                  <input
                    type="text"
                    placeholder="UPC / EAN barcode"
                    value={barcode}
                    onChange={(e) => setBarcode(e.target.value)}
                    onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); handleScan(); } }}
                    className="flex-1 bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-3 py-1.5 text-xs text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none transition-colors"
                  />
                  <button
                    type="button"
                    onClick={handleScan}
                    disabled={scanning || !barcode.trim()}
                    className="px-3 py-1.5 bg-stone-800 hover:bg-stone-700 text-[var(--text-secondary)] text-xs rounded-lg disabled:opacity-50 transition-colors cursor-pointer"
                  >
                    {scanning ? '...' : 'Look up'}
                  </button>
                  <button
                    type="button"
                    onClick={() => { setShowBarcode(false); setBarcode(''); setScanError(''); }}
                    className="px-2 py-1.5 text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] cursor-pointer"
                  >
                    cancel
                  </button>
                </div>
                {scanError && <p className="text-[var(--accent)] text-xs mt-1">{scanError}</p>}
              </div>
            )}
          </div>
        </div>

        {/* Tree */}
        <div className="flex-1 overflow-y-auto">
          {loading && <p className="text-[var(--text-muted)] text-center py-10 text-sm">Loading ingredients…</p>}
          {error && <p className="text-red-400 text-center py-10 text-sm">{error}</p>}
          {!loading && !error && filteredTree.length === 0 && (
            <p className="text-[var(--text-muted)] text-center py-10 text-sm">
              {search ? 'No matching ingredients.' : 'No recipe-referenced ingredients yet.'}
            </p>
          )}
          {!loading && !error && filteredTree.map((node) => (
            <TreeNode
              key={node.id}
              node={node}
              depth={0}
              isRoot
              isExpanded={isExpanded}
              toggle={toggle}
              inBarSet={inBarSet}
              inBarCount={inBarCount}
              adding={adding}
              onAdd={handleAdd}
              onOpenBottle={handleOpenBottle}
            />
          ))}
        </div>

        {/* Footer */}
        <div className="px-5 py-3 border-t border-[var(--border-subtle)] flex items-center justify-between">
          <span className="text-xs text-[var(--text-muted)]">
            {bottles.filter((b) => b.is_active).length} in bar
          </span>
          <button
            onClick={onClose}
            className="px-4 py-1.5 bg-stone-800 hover:bg-stone-700 text-[var(--text-secondary)] text-sm rounded-lg cursor-pointer transition-colors"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}

interface TreeNodeProps {
  node: Ingredient;
  depth: number;
  isRoot?: boolean;
  isExpanded: (id: number) => boolean;
  toggle: (id: number) => void;
  inBarSet: Set<number>;
  inBarCount: (node: Ingredient) => number;
  adding: Set<number>;
  onAdd: (ing: Ingredient) => void;
  onOpenBottle: (ingredientId: number) => void;
}

function TreeNode({
  node,
  depth,
  isRoot,
  isExpanded,
  toggle,
  inBarSet,
  inBarCount,
  adding,
  onAdd,
  onOpenBottle,
}: TreeNodeProps) {
  const hasChildren = (node.children?.length || 0) > 0;
  const open = isExpanded(node.id);
  const inBar = inBarSet.has(node.id);
  const isAdding = adding.has(node.id);

  const handleRowClick = () => {
    if (hasChildren) {
      toggle(node.id);
    } else if (inBar) {
      onOpenBottle(node.id);
    } else {
      onAdd(node);
    }
  };

  const rootCount = isRoot && hasChildren ? inBarCount(node) : 0;

  return (
    <>
      <div
        role="button"
        tabIndex={0}
        onClick={handleRowClick}
        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); handleRowClick(); } }}
        className={`flex items-center gap-2 px-3 py-2.5 hover:bg-stone-800/40 cursor-pointer border-b border-[var(--border-subtle)]/40 ${
          isRoot ? 'bg-[var(--bg-base)]/40 font-medium' : ''
        }`}
        style={{ paddingLeft: `${0.75 + depth * 1.1}rem` }}
      >
        {/* Disclosure chevron */}
        {hasChildren ? (
          <span
            className={`inline-block text-[var(--text-muted)] text-xs w-3 transition-transform ${open ? 'rotate-90' : ''}`}
            aria-hidden
          >
            ▶
          </span>
        ) : (
          <span className="inline-block w-3" aria-hidden />
        )}

        {/* Name */}
        <span className={`flex-1 truncate ${isRoot ? 'text-sm text-[var(--text-primary)]' : 'text-sm text-[var(--text-secondary)]'}`}>
          {node.name}
        </span>

        {/* Right side: state */}
        {isRoot && rootCount > 0 && (
          <span className="text-xs text-[var(--text-muted)]">{rootCount} in bar</span>
        )}

        {!isRoot && (
          inBar ? (
            <button
              onClick={(e) => { e.stopPropagation(); onOpenBottle(node.id); }}
              className="text-xs text-[var(--gold)] hover:underline cursor-pointer"
              title="View this bottle"
            >
              ✓ in bar
            </button>
          ) : (
            <button
              onClick={(e) => { e.stopPropagation(); onAdd(node); }}
              disabled={isAdding}
              className="text-xs text-[var(--text-muted)] hover:text-[var(--gold)] disabled:opacity-50 cursor-pointer px-2 py-0.5 rounded border border-[var(--border-subtle)] hover:border-[var(--gold-border)] transition-colors"
            >
              {isAdding ? '…' : '+ Add'}
            </button>
          )
        )}
      </div>

      {open && hasChildren && node.children!.map((child) => (
        <TreeNode
          key={child.id}
          node={child}
          depth={depth + 1}
          isExpanded={isExpanded}
          toggle={toggle}
          inBarSet={inBarSet}
          inBarCount={inBarCount}
          adding={adding}
          onAdd={onAdd}
          onOpenBottle={onOpenBottle}
        />
      ))}
    </>
  );
}
