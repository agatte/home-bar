import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import type { Order, Recipe } from '../types';
import { usePolling } from '../hooks/usePolling';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';
import { formatAmount, convertToOz, parseSteps } from '../lib/recipe';
import { detectTechnique } from '../lib/technique';
import StepTimer from '../components/StepTimer';

type AdvanceLabel = 'Start Making' | 'Mark Ready' | 'Delivered';

export default function Bartender() {
  const navigate = useNavigate();
  const { data: ordersData, refetch } = usePolling<{ orders: Order[] }>('/api/orders', 2500);

  const orders = ordersData?.orders ?? [];
  const making = orders.filter(o => o.status === 'making').sort(byCreatedAt);
  const pending = orders.filter(o => o.status === 'pending').sort(byCreatedAt);
  const ready = orders.filter(o => o.status === 'ready').sort(byCreatedAt);

  // Current order: oldest making, else oldest ready (awaiting delivery), else oldest pending.
  // Ready sits between making and pending so a finished drink can be marked delivered
  // before the host starts the next one.
  const current: Order | null = making[0] ?? ready[0] ?? pending[0] ?? null;
  const upNext = current
    ? [...pending, ...making.slice(1), ...ready.slice(1)].filter(o => o.id !== current.id).slice(0, 3)
    : [];

  // Checked-off steps — keyed by order id so switching orders resets state naturally
  const [checkedSteps, setCheckedSteps] = useState<Record<number, Set<number>>>({});
  const toggleStep = (orderId: number, idx: number) => {
    setCheckedSteps(prev => {
      const next = new Set(prev[orderId] ?? []);
      if (next.has(idx)) next.delete(idx); else next.add(idx);
      return { ...prev, [orderId]: next };
    });
  };

  // Fetch recipe detail for the current order (includes ingredients)
  const { data: recipe } = useApi<Recipe>(current ? `/api/recipes/${current.recipe_id}` : '');

  const steps = useMemo(
    () => (recipe ? parseSteps(recipe.instructions, recipe.ingredients || []) : []),
    [recipe],
  );

  const accent = recipe?.color_hex || 'var(--gold)';
  const accentSoft = recipe?.color_hex ? `${recipe.color_hex}20` : 'var(--gold-dim)';

  // Clear lingering step state for orders that have disappeared from the board
  useEffect(() => {
    setCheckedSteps(prev => {
      const active = new Set(orders.map(o => o.id));
      const next: typeof prev = {};
      for (const [id, set] of Object.entries(prev)) {
        if (active.has(Number(id))) next[Number(id)] = set;
      }
      return next;
    });
  }, [orders]);

  const advance = async () => {
    if (!current) return;
    if (current.status === 'pending') {
      await api.patch(`/api/orders/${current.id}/status`, { status: 'making' });
    } else if (current.status === 'making') {
      await api.patch(`/api/orders/${current.id}/status`, { status: 'ready' });
    } else if (current.status === 'ready') {
      await api.post(`/api/orders/${current.id}/complete?deduct_stock=true`);
    }
    refetch();
  };

  const cancel = async () => {
    if (!current) return;
    await api.delete(`/api/orders/${current.id}`);
    refetch();
  };

  const advanceLabel: AdvanceLabel | null = !current
    ? null
    : current.status === 'pending'
      ? 'Start Making'
      : current.status === 'making'
        ? 'Mark Ready'
        : current.status === 'ready'
          ? 'Delivered'
          : null;

  return (
    <div className="min-h-screen flex flex-col noise-bg text-[var(--text-primary)]">
      {/* Accent glow */}
      {recipe?.color_hex && (
        <div
          className="fixed inset-x-0 top-0 h-[420px] pointer-events-none z-0 opacity-40"
          style={{ background: `radial-gradient(ellipse at 30% 0%, ${recipe.color_hex}30 0%, transparent 70%)` }}
        />
      )}

      {/* Top strip */}
      <header className="relative z-20 flex items-center justify-between px-6 h-14 border-b border-[var(--border-subtle)]"
        style={{ background: 'rgba(10,10,10,0.7)', backdropFilter: 'blur(20px)' }}>
        <button
          onClick={() => navigate('/orders')}
          className="flex items-center gap-2 px-4 h-10 rounded-full text-sm text-[var(--text-muted)] hover:text-[var(--text-primary)] border border-[var(--border)] cursor-pointer transition-colors"
        >
          <span className="text-base">&larr;</span> Exit
        </button>
        <p className="text-xs uppercase tracking-[0.25em] text-[var(--text-muted)]">
          {current ? `Making for ${current.guest_name}` : 'Bartender'}
        </p>
        <div className="w-[76px]" />
      </header>

      {/* Empty state */}
      {!current && (
        <div className="flex-1 flex flex-col items-center justify-center text-center px-6 relative z-10">
          <h1 className="text-5xl font-medium text-[var(--text-secondary)] mb-4"
            style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
            All caught up
          </h1>
          <p className="text-[var(--text-muted)] mb-8">The queue is empty — waiting on guests.</p>
          <Link
            to="/orders"
            className="px-6 py-3 rounded-full text-sm border border-[var(--border)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:border-[var(--gold-border)] cursor-pointer transition-colors"
          >
            Back to queue
          </Link>
        </div>
      )}

      {/* Main workspace */}
      {current && recipe && (
        <div className="flex-1 flex relative z-10">
          {/* Current drink — main panel */}
          <section className="flex-1 px-10 py-8 flex flex-col min-w-0">
            {/* Recipe header */}
            <div className="flex items-start gap-6 mb-8">
              {recipe.image_url ? (
                <img src={recipe.image_url} alt={recipe.name}
                  className="w-28 h-28 rounded-2xl object-cover shrink-0"
                  style={{ border: `1px solid ${accent}40` }} />
              ) : (
                <div className="w-28 h-28 rounded-2xl shrink-0"
                  style={{ background: accentSoft, border: `1px solid ${accent}40` }} />
              )}
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2 mb-2">
                  <span className="text-xs uppercase tracking-[0.2em] px-2.5 py-1 rounded-full"
                    style={{ color: accent, background: accentSoft, border: `1px solid ${accent}40` }}>
                    {current.status}
                  </span>
                  {recipe.glass_type && (
                    <span className="text-xs px-2.5 py-1 rounded-full border border-[var(--border)] text-[var(--text-muted)]">
                      {recipe.glass_type}
                    </span>
                  )}
                </div>
                <h1 className="text-5xl font-medium tracking-tight truncate"
                  style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
                  {recipe.name}
                </h1>
                {current.notes && (
                  <p className="mt-3 text-sm italic text-[var(--text-secondary)] px-3 py-2 rounded-lg inline-block"
                    style={{ background: 'var(--bg-base)' }}>
                    &ldquo;{current.notes}&rdquo;
                  </p>
                )}
              </div>
            </div>

            {/* Two columns: ingredients + steps */}
            <div className="grid grid-cols-1 lg:grid-cols-5 gap-6 flex-1 min-h-0">
              {/* Ingredients */}
              <div className="lg:col-span-2">
                <h2 className="text-xs uppercase tracking-[0.25em] text-[var(--text-muted)] mb-4">Ingredients</h2>
                <ul className="space-y-0 glass-card p-5">
                  {(recipe.ingredients || []).filter(ri => !ri.is_garnish).map(ri => {
                    const { amount, unit } = convertToOz(ri.amount, ri.unit);
                    return (
                      <li key={ri.id} className="flex items-center justify-between py-3 border-b border-[var(--border-subtle)] last:border-0">
                        <span className="text-[15px] text-[var(--text-primary)]">{ri.ingredient_name}</span>
                        {amount != null && (
                          <span className="font-mono text-[15px] ml-4 shrink-0" style={{ color: accent }}>
                            {formatAmount(amount)}
                            {unit && <span className="text-[var(--text-muted)] text-xs ml-1">{unit}</span>}
                          </span>
                        )}
                      </li>
                    );
                  })}
                </ul>
                {(recipe.ingredients || []).some(ri => ri.is_garnish) && (
                  <p className="mt-3 text-xs text-[var(--text-muted)]">
                    Garnish: {(recipe.ingredients || []).filter(ri => ri.is_garnish).map(g => g.ingredient_name.toLowerCase()).join(', ')}
                  </p>
                )}
              </div>

              {/* Steps */}
              <div className="lg:col-span-3">
                <h2 className="text-xs uppercase tracking-[0.25em] text-[var(--text-muted)] mb-4">Steps</h2>
                <ol className="space-y-3">
                  {steps.map((step, idx) => {
                    const checked = checkedSteps[current.id]?.has(idx) ?? false;
                    const technique = detectTechnique(step);
                    const resolvedAccent = recipe.color_hex || '#d4af37';
                    return (
                      <li key={idx}>
                        <div
                          className="flex items-start gap-4 p-4 rounded-xl border transition-all"
                          style={{
                            borderColor: checked ? `${accent}50` : 'var(--border-subtle)',
                            background: checked ? accentSoft : 'var(--bg-surface)',
                          }}
                        >
                          <button
                            type="button"
                            onClick={() => toggleStep(current.id, idx)}
                            aria-label={checked ? 'Mark step incomplete' : 'Mark step done'}
                            className="w-12 h-12 rounded-full shrink-0 flex items-center justify-center text-lg font-mono cursor-pointer transition-colors"
                            style={{
                              border: `1.5px solid ${checked ? accent : 'var(--border)'}`,
                              color: checked ? accent : 'var(--text-muted)',
                              background: checked ? `${accent}15` : 'transparent',
                            }}
                          >
                            {checked ? '\u2713' : idx + 1}
                          </button>
                          <div className="flex-1 min-w-0">
                            <button
                              type="button"
                              onClick={() => toggleStep(current.id, idx)}
                              className="w-full text-left cursor-pointer"
                            >
                              <p
                                className={`text-[17px] leading-relaxed pt-2 ${checked ? 'line-through opacity-60' : ''}`}
                                style={{ color: 'var(--text-secondary)' }}
                              >
                                {step}
                              </p>
                            </button>
                            {technique && !checked && (
                              <div className="mt-3">
                                <StepTimer
                                  durationSec={technique.durationSec}
                                  label={technique.label}
                                  accentColor={resolvedAccent}
                                  resetKey={`${current.id}:${idx}`}
                                  onComplete={() => {
                                    if (!(checkedSteps[current.id]?.has(idx))) {
                                      toggleStep(current.id, idx);
                                    }
                                  }}
                                />
                              </div>
                            )}
                          </div>
                        </div>
                      </li>
                    );
                  })}
                </ol>
              </div>
            </div>

            {/* Action bar */}
            <div className="mt-8 pt-6 border-t border-[var(--border-subtle)] flex gap-4">
              {advanceLabel && (
                <button
                  onClick={advance}
                  className="flex-1 h-[72px] rounded-2xl text-xl font-medium tracking-wide cursor-pointer transition-all active:scale-[0.99]"
                  style={{
                    background: accent,
                    color: '#000',
                    boxShadow: `0 8px 30px -10px ${accent}`,
                  }}
                >
                  {advanceLabel}
                </button>
              )}
              <button
                onClick={cancel}
                className="px-6 h-[72px] rounded-2xl text-base font-medium border cursor-pointer transition-colors"
                style={{
                  borderColor: 'var(--border)',
                  color: 'var(--text-muted)',
                  background: 'transparent',
                }}
              >
                Cancel order
              </button>
            </div>
          </section>

          {/* Up Next */}
          <aside className="w-[280px] shrink-0 border-l border-[var(--border-subtle)] px-5 py-8"
            style={{ background: 'rgba(10,10,10,0.4)' }}>
            <h2 className="text-xs uppercase tracking-[0.25em] text-[var(--text-muted)] mb-5">Up Next</h2>
            {upNext.length === 0 ? (
              <p className="text-sm text-[var(--text-muted)] italic">Nothing queued.</p>
            ) : (
              <ol className="space-y-3">
                {upNext.map(o => (
                  <li key={o.id} className="glass-card p-4">
                    <p className="text-sm font-semibold text-[var(--text-primary)] truncate">{o.guest_name}</p>
                    <p className="text-[var(--gold)] text-sm mt-0.5 truncate"
                      style={{ fontFamily: "'Playfair Display', serif" }}>
                      {o.recipe_name}
                    </p>
                    {o.notes && (
                      <p className="text-xs text-[var(--text-muted)] italic mt-1.5 truncate">&ldquo;{o.notes}&rdquo;</p>
                    )}
                  </li>
                ))}
              </ol>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}

function byCreatedAt(a: Order, b: Order): number {
  const ta = a.created_at ? new Date(a.created_at).getTime() : 0;
  const tb = b.created_at ? new Date(b.created_at).getTime() : 0;
  return ta - tb;
}
