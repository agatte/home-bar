import { useState } from 'react';
import type { Bottle } from '../types';
import api from '../lib/api';

interface BottleCardProps {
  bottle: Bottle;
  onUpdate?: () => void;
}

export default function BottleCard({ bottle, onUpdate }: BottleCardProps) {
  const [pct, setPct] = useState(bottle.current_amount_pct);
  const [saving, setSaving] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [editingNotes, setEditingNotes] = useState(false);
  const [notesDraft, setNotesDraft] = useState(bottle.notes || '');
  const [savingNotes, setSavingNotes] = useState(false);

  const handleDelete = async () => {
    await api.delete(`/api/bottles/${bottle.id}`);
    onUpdate?.();
  };

  const handleSaveNotes = async () => {
    setSavingNotes(true);
    try {
      await api.put(`/api/bottles/${bottle.id}`, {
        notes: notesDraft.trim() || null,
      });
      setEditingNotes(false);
      onUpdate?.();
    } finally {
      setSavingNotes(false);
    }
  };

  const isLow = pct <= bottle.low_stock_threshold;
  const isEmpty = pct === 0;

  const pctColor = isEmpty ? 'text-[var(--text-muted)]' : pct > 50 ? 'text-[var(--gold)]' : pct > 20 ? 'text-amber-600' : 'text-red-400';
  const barColor = isEmpty ? 'bg-[var(--border)]' : pct > 50 ? 'bg-[var(--gold)]' : pct > 20 ? 'bg-amber-700' : 'bg-red-500';

  const typeName = bottle.ingredient_type;
  const nameLower = bottle.name.toLowerCase();
  const showType = typeName && typeName.toLowerCase() !== nameLower;
  const showBrand = bottle.brand && !nameLower.includes(bottle.brand.toLowerCase());

  const handleSlider = (e: React.ChangeEvent<HTMLInputElement>) => setPct(parseInt(e.target.value, 10));
  const handleSliderEnd = () => {
    setSaving(true);
    api.patch(`/api/bottles/${bottle.id}/stock`, { amount_pct: pct })
      .then(() => onUpdate?.())
      .catch(console.error)
      .finally(() => setSaving(false));
  };

  return (
    <div className={`glass-card p-5 transition-all duration-200 ${
      isLow ? '!border-red-500/20' : ''
    } hover:border-[var(--gold-border)]`}>
      <div className="flex items-start justify-between mb-4">
        <div className="min-w-0 flex-1">
          <h3 className="text-sm font-semibold text-[var(--text-primary)] truncate">{bottle.name}</h3>
          {showType && <p className="text-xs text-[var(--gold)] opacity-70 mt-0.5">{typeName}</p>}
          {showBrand && <p className="text-xs text-[var(--text-muted)]">{bottle.brand}</p>}
        </div>
        <div className="flex items-center gap-2 shrink-0 ml-3">
          <span className={`text-sm font-mono font-semibold ${pctColor}`}>{pct}%</span>
          {!confirming ? (
            <button
              onClick={() => setConfirming(true)}
              className="text-[var(--text-muted)] hover:text-red-400 text-xs transition-colors cursor-pointer w-5 h-5 flex items-center justify-center rounded-full hover:bg-red-500/10"
              title="Remove"
            >
              &times;
            </button>
          ) : (
            <div className="flex gap-1.5">
              <button onClick={handleDelete} className="text-xs text-red-400 hover:text-red-300 cursor-pointer">yes</button>
              <button onClick={() => setConfirming(false)} className="text-xs text-[var(--text-muted)] cursor-pointer">no</button>
            </div>
          )}
        </div>
      </div>

      {/* Stock bar */}
      <div className="relative">
        <div className="h-1 bg-[var(--border-subtle)] rounded-full overflow-hidden">
          <div className={`h-full ${barColor} rounded-full transition-all duration-300`} style={{ width: `${pct}%` }} />
        </div>
        <input
          type="range" min={0} max={100} value={pct}
          onChange={handleSlider} onMouseUp={handleSliderEnd} onTouchEnd={handleSliderEnd}
          className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
        />
      </div>

      <div className="flex items-center justify-between mt-2.5">
        <span className="text-xs text-[var(--text-muted)]">{bottle.volume_ml}ml</span>
        {isLow && !isEmpty && <span className="text-xs text-red-400/70">Low</span>}
        {isEmpty && <span className="text-xs text-[var(--text-muted)]">Empty</span>}
        {saving && <span className="text-xs text-[var(--text-muted)]">Saving...</span>}
      </div>

      {/* Tasting notes */}
      <div className="mt-3 pt-3 border-t border-[var(--border-subtle)]">
        {editingNotes ? (
          <div className="space-y-2">
            <textarea
              value={notesDraft}
              onChange={(e) => setNotesDraft(e.target.value)}
              rows={2}
              placeholder="Tasting notes (e.g., smoky, sweeter than Maker's)"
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
                onClick={handleSaveNotes}
                disabled={savingNotes}
                className="text-xs text-[var(--gold)] hover:text-amber-400 disabled:opacity-50 cursor-pointer"
              >
                {savingNotes ? 'saving...' : 'save'}
              </button>
            </div>
          </div>
        ) : bottle.notes ? (
          <button
            onClick={() => setEditingNotes(true)}
            className="w-full text-left cursor-pointer group"
          >
            <p className="text-xs text-[var(--text-secondary)] italic leading-relaxed group-hover:text-[var(--text-primary)] transition-colors">
              &ldquo;{bottle.notes}&rdquo;
            </p>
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
    </div>
  );
}
