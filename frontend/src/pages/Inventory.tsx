import { useCallback, useEffect, useMemo, useState } from 'react';
import type { Bottle, Ingredient } from '../types';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';

const STOCKED_ROOTS = new Set(['Spirits', 'Liqueurs', 'Wines & Fortified']);

interface InventoryCounts {
  stocked: number;
  pantry: number;
  lowStock: number;
}

export default function Inventory() {
  const { data, refetch, error: bottleError, loading: bottlesLoading } = useApi<{ bottles: Bottle[]; count: number }>('/api/bottles/');
  const [tree, setTree] = useState<Ingredient[]>([]);
  const [treeLoading, setTreeLoading] = useState(true);
  const [saveError, setSaveError] = useState('');
  const [treeError, setTreeError] = useState('');

  const [search, setSearch] = useState('');
  const [onlyMine, setOnlyMine] = useState(false);
  const [lowOnly, setLowOnly] = useState(false);

  const [expanded, setExpanded] = useState<Set<number>>(new Set());
  const [expandedBottle, setExpandedBottle] = useState<number | null>(null);
  const [busy, setBusy] = useState<Set<number>>(new Set());

  useEffect(() => {
    setTreeLoading(true);
    api.get<{ tree: Ingredient[] }>('/api/ingredients/tree?only_in_recipes=true')
      .then((d) => setTree(d.tree))
      .catch((err) => setTreeError(err instanceof Error ? err.message : 'Failed to load ingredients'))
      .finally(() => setTreeLoading(false));
  }, []);

  const bottles = useMemo(() => data?.bottles ?? [], [data]);

  const bottleByIngredientId = useMemo(() => {
    const m = new Map<number, Bottle>();
    for (const b of bottles) {
      if (b.is_active && !m.has(b.ingredient_id)) m.set(b.ingredient_id, b);
    }
    return m;
  }, [bottles]);

  const ingToRoot = useMemo(() => {
    const m = new Map<number, string>();
    const walk = (node: Ingredient, root: string) => {
      m.set(node.id, root);
      (node.children || []).forEach((c) => walk(c, root));
    };
    tree.forEach((r) => walk(r, r.name));
    return m;
  }, [tree]);

  const isStocked = useCallback((ingredientId: number) => STOCKED_ROOTS.has(ingToRoot.get(ingredientId) || ''), [ingToRoot]);

  // Pre-compute owned/total per root from the unfiltered tree so counts don't shift with filters
  const rootCounts = useMemo(() => {
    const m = new Map<string, { owned: number; total: number }>();
    const walkLeaves = (n: Ingredient, root: string) => {
      if (!n.children?.length || bottleByIngredientId.has(n.id)) {
        const c = m.get(root) || { owned: 0, total: 0 };
        c.total++;
        if (bottleByIngredientId.has(n.id)) c.owned++;
        m.set(root, c);
      }
      (n.children || []).forEach((child) => walkLeaves(child, root));
    };
    tree.forEach((r) => walkLeaves(r, r.name));
    return m;
  }, [tree, bottleByIngredientId]);

  const counts: InventoryCounts = useMemo(() => {
    let stocked = 0;
    let pantry = 0;
    let lowStock = 0;
    for (const b of bottles) {
      if (!b.is_active) continue;
      if (isStocked(b.ingredient_id)) {
        stocked++;
        if (b.current_amount_pct <= b.low_stock_threshold) lowStock++;
      } else {
        pantry++;
      }
    }
    return { stocked, pantry, lowStock };
  }, [bottles, isStocked]);

  // Filter tree: search → only mine → low stock
  const filteredTree = useMemo(() => {
    const q = search.trim().toLowerCase();
    const filterNode = (node: Ingredient): Ingredient | null => {
      const filteredChildren = (node.children || [])
        .map(filterNode)
        .filter((c): c is Ingredient => c !== null);

      const owned = bottleByIngredientId.get(node.id);
      const matchesSearch = !q || node.name.toLowerCase().includes(q)
        || !!owned?.name.toLowerCase().includes(q) || !!owned?.brand?.toLowerCase().includes(q);
      const ownedMatchesLow =
        owned && isStocked(node.id) && owned.current_amount_pct <= owned.low_stock_threshold;

      let keep = matchesSearch;
      if (onlyMine) keep = keep && !!owned;
      if (lowOnly) keep = keep && !!ownedMatchesLow;

      if (keep || filteredChildren.length > 0) {
        return { ...node, children: filteredChildren };
      }
      return null;
    };
    return tree.map(filterNode).filter((n): n is Ingredient => n !== null);
  }, [tree, search, onlyMine, lowOnly, bottleByIngredientId, isStocked]);

  const filterActive = !!search.trim() || onlyMine || lowOnly;

  const isExpanded = (id: number) => filterActive || expanded.has(id);

  const toggleExpanded = (id: number) => {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const markBusy = (id: number, on: boolean) => {
    setBusy((prev) => {
      const next = new Set(prev);
      if (on) next.add(id);
      else next.delete(id);
      return next;
    });
  };

  const handleAdd = async (ing: Ingredient) => {
    if (busy.has(ing.id)) return;
    markBusy(ing.id, true);
    try {
      await api.post('/api/bottles/', {
        name: ing.name,
        ingredient_id: ing.id,
        volume_ml: 750,
        current_amount_pct: 100,
      });
      setSaveError('');
      refetch();
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : 'Inventory could not be saved');
    } finally {
      markBusy(ing.id, false);
    }
  };

  const handleRemove = async (bottleId: number) => {
    try {
      await api.delete(`/api/bottles/${bottleId}`);
      if (expandedBottle === bottleId) setExpandedBottle(null);
      setSaveError('');
      refetch();
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : 'Inventory could not be saved');
    }
  };

  const handleStockChange = async (bottleId: number, pct: number) => {
    try {
      await api.patch(`/api/bottles/${bottleId}/stock`, { amount_pct: pct });
      setSaveError('');
      refetch();
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : 'Inventory could not be saved');
    }
  };

  const handleNotesUpdate = async (bottleId: number, notes: string) => {
    try {
      await api.put(`/api/bottles/${bottleId}`, { notes: notes.trim() || null });
      setSaveError('');
      refetch();
    } catch (err) {
      setSaveError(err instanceof Error ? err.message : 'Inventory could not be saved');
    }
  };

  return (
    <div>
      <div className="flex items-end justify-between mb-8">
        <div>
          <h1 className="text-4xl text-[var(--text-primary)] mb-2">My Bar</h1>
          <p className="text-[var(--text-muted)] text-sm">
            <span>{counts.stocked} stocked</span>
            <span className="mx-2 text-[var(--border)]">·</span>
            <span>{counts.pantry} pantry</span>
            {counts.lowStock > 0 && (
              <>
                <span className="mx-2 text-[var(--border)]">·</span>
                <span className="text-red-400">{counts.lowStock} running low</span>
              </>
            )}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3 mb-6">
        <input
          type="text"
          placeholder="Search ingredients..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="bg-[var(--bg-surface)] border border-[var(--border)] rounded-full px-5 py-2.5 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none transition-colors w-64"
        />
        <button
          onClick={() => setOnlyMine(!onlyMine)}
          className={`px-4 py-2.5 text-xs rounded-full border transition-all duration-200 cursor-pointer ${
            onlyMine
              ? 'bg-[var(--gold-dim)] border-[var(--gold-border)] text-[var(--gold)]'
              : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
          }`}
        >
          Only what I have
        </button>
        <button
          onClick={() => setLowOnly(!lowOnly)}
          className={`px-4 py-2.5 text-xs rounded-full border transition-all duration-200 cursor-pointer ${
            lowOnly
              ? 'bg-[var(--danger-dim)] border-red-500/30 text-red-400'
              : 'border-[var(--border)] text-[var(--text-muted)] hover:text-[var(--text-secondary)]'
          }`}
        >
          Low stock
        </button>
      </div>

      {saveError && <p role="alert" className="text-red-300">{saveError}</p>}
      {bottleError && <p role="alert" className="text-red-400">Could not load bottles. <button onClick={refetch}>Retry</button></p>}
      {treeLoading && <p className="text-[var(--text-muted)] text-center py-20">Loading...</p>}
      {treeError && <p className="text-red-400 text-center py-20">{treeError}</p>}

      {!bottleError && !bottlesLoading && !treeLoading && !treeError && filteredTree.length === 0 && (
        <div className="text-center py-24">
          <h2 className="text-2xl text-[var(--text-muted)] mb-3">
            {bottles.length === 0
              ? 'Your bar is empty — start tapping things you have'
              : 'No ingredients match'}
          </h2>
        </div>
      )}

      <div className="border border-[var(--border)] rounded-xl overflow-hidden">
        {!bottleError && !bottlesLoading && filteredTree.map((root) => (
          <CategoryNode
            key={root.id}
            node={root}
            depth={0}
            isRoot
            stocked={STOCKED_ROOTS.has(root.name)}
            rootName={root.name}
            rootCounts={rootCounts}
            isExpanded={isExpanded}
            toggleExpanded={toggleExpanded}
            bottleByIngredientId={bottleByIngredientId}
            expandedBottle={expandedBottle}
            setExpandedBottle={setExpandedBottle}
            busy={busy}
            onAdd={handleAdd}
            onRemove={handleRemove}
            onStockChange={handleStockChange}
            onNotesUpdate={handleNotesUpdate}
          />
        ))}
      </div>
    </div>
  );
}

interface NodeProps {
  node: Ingredient;
  depth: number;
  isRoot?: boolean;
  stocked: boolean;
  rootName: string;
  rootCounts: Map<string, { owned: number; total: number }>;
  isExpanded: (id: number) => boolean;
  toggleExpanded: (id: number) => void;
  bottleByIngredientId: Map<number, Bottle>;
  expandedBottle: number | null;
  setExpandedBottle: (id: number | null) => void;
  busy: Set<number>;
  onAdd: (ing: Ingredient) => void;
  onRemove: (bottleId: number) => void;
  onStockChange: (bottleId: number, pct: number) => void;
  onNotesUpdate: (bottleId: number, notes: string) => void;
}

function CategoryNode(props: NodeProps) {
  const { node, depth, isRoot, stocked, rootName, rootCounts, isExpanded, toggleExpanded, bottleByIngredientId } = props;
  const hasChildren = (node.children?.length || 0) > 0;
  const open = isExpanded(node.id);

  const rootBadge = isRoot ? rootCounts.get(rootName) || { owned: 0, total: 0 } : null;

  const owned = bottleByIngredientId.get(node.id);

  return (
    <div>
      {isRoot ? (
        <div
          role="button"
          tabIndex={0}
          onClick={() => toggleExpanded(node.id)}
          onKeyDown={(e) => { if (e.target !== e.currentTarget) return; if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggleExpanded(node.id); } }}
          className="flex items-center gap-2 px-4 py-3 bg-[var(--bg-surface)] hover:bg-[var(--bg-base)]/50 border-b border-[var(--border)] cursor-pointer"
        >
          <span className={`inline-block text-[var(--text-muted)] text-xs w-3 transition-transform ${open ? 'rotate-90' : ''}`}>▶</span>
          <span className="flex-1 text-sm font-medium tracking-wide uppercase text-[var(--text-primary)]">{node.name}</span>
          <span className="text-xs text-[var(--text-muted)]">
            {rootBadge!.owned} / {rootBadge!.total} {stocked ? 'stocked' : 'in pantry'}
          </span>
        </div>
      ) : (
        <Row
          {...props}
          owned={owned}
          hasChildren={hasChildren}
          open={open}
        />
      )}

      {open && hasChildren && (
        <div className={isRoot ? '' : ''}>
          {node.children!.map((child) => (
            <CategoryNode
              key={child.id}
              {...props}
              node={child}
              depth={depth + 1}
              isRoot={false}
            />
          ))}
        </div>
      )}
    </div>
  );
}

interface RowProps extends NodeProps {
  owned: Bottle | undefined;
  hasChildren: boolean;
  open: boolean;
}

function Row(props: RowProps) {
  const {
    node,
    depth,
    stocked,
    hasChildren,
    open,
    toggleExpanded,
    owned,
    expandedBottle,
    setExpandedBottle,
    busy,
    onAdd,
    onRemove,
    onStockChange,
    onNotesUpdate,
  } = props;

  const isAdding = busy.has(node.id);
  const detailOpen = !!owned && expandedBottle === owned.id;

  const handleRowClick = () => {
    if (hasChildren) {
      toggleExpanded(node.id);
    } else if (owned) {
      // Toggle inline detail (stocked) or no-op (pantry — use ⋯ for delete)
      if (stocked) {
        setExpandedBottle(detailOpen ? null : owned.id);
      }
    } else {
      onAdd(node);
    }
  };

  const padLeft = `${0.75 + depth * 1.1}rem`;

  return (
    <>
      <div
        role="button"
        tabIndex={0}
        onClick={handleRowClick}
        onKeyDown={(e) => { if (e.target !== e.currentTarget) return; if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); handleRowClick(); } }}
        className={`flex items-center gap-2 px-3 py-2.5 hover:bg-stone-800/30 cursor-pointer border-b border-[var(--border-subtle)]/40 ${
          owned ? 'bg-[var(--bg-base)]/20' : ''
        }`}
        style={{ paddingLeft: padLeft }}
      >
        {hasChildren ? (
          <span className={`inline-block text-[var(--text-muted)] text-xs w-3 transition-transform ${open ? 'rotate-90' : ''}`}>▶</span>
        ) : (
          <Mark stocked={stocked} owned={!!owned} />
        )}

        <span className={`flex-1 truncate text-sm ${owned ? 'text-[var(--text-primary)]' : 'text-[var(--text-secondary)]'}`}>
          {node.name}
        </span>

        {/* Right side */}
        {!hasChildren && stocked && owned && (
          <>
            <div className="w-20 h-1 bg-[var(--border-subtle)] rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full ${stockBarColor(owned.current_amount_pct)}`}
                style={{ width: `${owned.current_amount_pct}%` }}
              />
            </div>
            <span className={`text-xs font-mono w-9 text-right ${stockTextColor(owned.current_amount_pct)}`}>
              {owned.current_amount_pct}%
            </span>
          </>
        )}

        {!hasChildren && !owned && (
          <button
            onClick={(e) => { e.stopPropagation(); onAdd(node); }}
            disabled={isAdding}
            className="text-xs text-[var(--text-muted)] hover:text-[var(--gold)] disabled:opacity-50 cursor-pointer px-2 py-0.5 rounded border border-[var(--border-subtle)] hover:border-[var(--gold-border)] transition-colors"
          >
            {isAdding ? '…' : stocked ? '+ Add' : '+ Check'}
          </button>
        )}

        {!hasChildren && !stocked && owned && (
          <button
            onClick={(e) => { e.stopPropagation(); setExpandedBottle(detailOpen ? null : owned.id); }}
            className="text-[var(--text-muted)] hover:text-[var(--text-primary)] text-sm cursor-pointer w-6 h-6 flex items-center justify-center rounded-full hover:bg-stone-800"
            aria-label="More options"
          >
            ⋯
          </button>
        )}

        {hasChildren && owned && (
          <button onClick={e => { e.stopPropagation(); setExpandedBottle(detailOpen ? null : owned.id); }}
            className="px-2 py-1 text-xs text-[var(--gold)]">Edit</button>
        )}
        {hasChildren && (
          <span className="text-xs text-[var(--text-muted)]">
            {countOwned(node, props.bottleByIngredientId)} owned
          </span>
        )}
      </div>

      {/* Inline detail */}
      {detailOpen && owned && (stocked ? (
        <StockedDetail
          bottle={owned}
          padLeft={`${0.75 + (depth + 1) * 1.1}rem`}
          onStockChange={(pct) => onStockChange(owned.id, pct)}
          onNotesUpdate={(n) => onNotesUpdate(owned.id, n)}
          onRemove={() => onRemove(owned.id)}
        />
      ) : (
        <PantryDetail
          padLeft={`${0.75 + (depth + 1) * 1.1}rem`}
          onRemove={() => onRemove(owned.id)}
        />
      ))}
    </>
  );
}

function Mark({ stocked, owned }: { stocked: boolean; owned: boolean }) {
  if (stocked) {
    return (
      <span
        className={`inline-block w-3 h-3 rounded-full border ${
          owned ? 'bg-[var(--gold)] border-[var(--gold)]' : 'border-[var(--border)]'
        }`}
        aria-hidden
      />
    );
  }
  return (
    <span
      className={`inline-block w-3 h-3 rounded-sm border flex items-center justify-center text-[10px] leading-none ${
        owned ? 'bg-[var(--gold)] border-[var(--gold)] text-black font-bold' : 'border-[var(--border)] text-transparent'
      }`}
      aria-hidden
    >
      ✓
    </span>
  );
}

function stockBarColor(pct: number) {
  if (pct === 0) return 'bg-[var(--border)]';
  if (pct > 50) return 'bg-[var(--gold)]';
  if (pct > 20) return 'bg-amber-700';
  return 'bg-red-500';
}

function stockTextColor(pct: number) {
  if (pct === 0) return 'text-[var(--text-muted)]';
  if (pct > 50) return 'text-[var(--gold)]';
  if (pct > 20) return 'text-amber-600';
  return 'text-red-400';
}

function countOwned(node: Ingredient, map: Map<number, Bottle>): number {
  let n = map.has(node.id) ? 1 : 0;
  for (const c of node.children || []) {
    n += countOwned(c, map);
  }
  return n;
}

interface StockedDetailProps {
  bottle: Bottle;
  padLeft: string;
  onStockChange: (pct: number) => void;
  onNotesUpdate: (notes: string) => void;
  onRemove: () => void;
}

function StockedDetail({ bottle, padLeft, onStockChange, onNotesUpdate, onRemove }: StockedDetailProps) {
  const [pct, setPct] = useState(bottle.current_amount_pct);
  const [editingNotes, setEditingNotes] = useState(false);
  const [notesDraft, setNotesDraft] = useState(bottle.notes || '');
  const [confirmDelete, setConfirmDelete] = useState(false);

  return (
    <div
      className="bg-[var(--bg-base)]/30 border-b border-[var(--border-subtle)]/40 py-3 pr-4 space-y-3"
      style={{ paddingLeft: padLeft }}
    >
      <div className="flex items-center gap-3">
        <span className="text-xs text-[var(--text-muted)] uppercase tracking-wider">Stock</span>
        <input
          type="range"
          min={0}
          max={100}
          value={pct}
          onChange={(e) => setPct(parseInt(e.target.value, 10))}
          aria-label="Stock percentage"
          onPointerUp={e => onStockChange(Number(e.currentTarget.value))}
          onKeyUp={e => { if (pct !== bottle.current_amount_pct) onStockChange(Number(e.currentTarget.value)); }}
          className="min-w-0 flex-1 cursor-pointer accent-[var(--gold)]"
        />
        <span className={`text-xs font-mono w-9 text-right ${stockTextColor(pct)}`}>{pct}%</span>
      </div>

      <div className="flex items-center gap-3 text-xs text-[var(--text-muted)]">
        <span>{bottle.volume_ml}ml</span>
        {bottle.brand && <span>· {bottle.brand}</span>}
        {bottle.cost && <span>· ${bottle.cost.toFixed(2)}</span>}
      </div>

      <div>
        {editingNotes ? (
          <div className="space-y-2">
            <textarea
              value={notesDraft}
              onChange={(e) => setNotesDraft(e.target.value)}
              rows={2}
              placeholder="Tasting notes"
              className="w-full bg-[var(--bg-base)] border border-[var(--border-subtle)] rounded-lg px-2.5 py-1.5 text-xs text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--accent)] focus:outline-none resize-none"
              autoFocus
            />
            <div className="flex gap-2 justify-end">
              <button
                onClick={() => { setNotesDraft(bottle.notes || ''); setEditingNotes(false); }}
                className="text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] cursor-pointer"
              >
                cancel
              </button>
              <button
                onClick={() => { onNotesUpdate(notesDraft); setEditingNotes(false); }}
                className="text-xs text-[var(--gold)] hover:text-amber-400 cursor-pointer"
              >
                save
              </button>
            </div>
          </div>
        ) : bottle.notes ? (
          <button
            onClick={() => setEditingNotes(true)}
            className="text-xs text-[var(--text-secondary)] italic hover:text-[var(--text-primary)] cursor-pointer text-left"
          >
            &ldquo;{bottle.notes}&rdquo;
          </button>
        ) : (
          <button
            onClick={() => setEditingNotes(true)}
            className="text-xs text-[var(--text-muted)] hover:text-[var(--text-secondary)] underline underline-offset-2 cursor-pointer"
          >
            + tasting notes
          </button>
        )}
      </div>

      <div className="flex justify-end">
        {!confirmDelete ? (
          <button
            onClick={() => setConfirmDelete(true)}
            className="text-xs text-[var(--text-muted)] hover:text-red-400 cursor-pointer"
          >
            Remove
          </button>
        ) : (
          <div className="flex gap-2 text-xs">
            <span className="text-[var(--text-muted)]">Remove?</span>
            <button onClick={onRemove} className="text-red-400 hover:text-red-300 cursor-pointer">yes</button>
            <button onClick={() => setConfirmDelete(false)} className="text-[var(--text-muted)] cursor-pointer">no</button>
          </div>
        )}
      </div>
    </div>
  );
}

function PantryDetail({ padLeft, onRemove }: { padLeft: string; onRemove: () => void }) {
  const [confirm, setConfirm] = useState(false);
  return (
    <div
      className="bg-[var(--bg-base)]/30 border-b border-[var(--border-subtle)]/40 py-2 pr-4 flex justify-end items-center gap-2 text-xs"
      style={{ paddingLeft: padLeft }}
    >
      {!confirm ? (
        <button onClick={() => setConfirm(true)} className="text-[var(--text-muted)] hover:text-red-400 cursor-pointer">
          Mark as out
        </button>
      ) : (
        <>
          <span className="text-[var(--text-muted)]">Remove?</span>
          <button onClick={onRemove} className="text-red-400 hover:text-red-300 cursor-pointer">yes</button>
          <button onClick={() => setConfirm(false)} className="text-[var(--text-muted)] cursor-pointer">no</button>
        </>
      )}
    </div>
  );
}
