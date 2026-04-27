import { useEffect, useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import type { Recipe } from '../types';
import { usePartyMode } from '../hooks/usePartyMode';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';

function useLocalIp() {
  const { data } = useApi<{ local_ip: string }>('/health');
  return data?.local_ip || window.location.hostname;
}

export default function Settings() {
  const party = usePartyMode();
  const { data: recipesData } = useApi<{ recipes: Recipe[]; total: number }>('/api/recipes/?limit=200');
  const allRecipes = recipesData?.recipes || [];

  const [importing, setImporting] = useState(false);
  const [importStats, setImportStats] = useState<{ imported: number; skipped: number; errors: number; total_fetched: number } | null>(null);
  const [importError, setImportError] = useState('');

  // Party controls
  const [partyName, setPartyName] = useState('');
  const [selectedRecipeIds, setSelectedRecipeIds] = useState<Set<number>>(new Set());
  const [venmoUsername, setVenmoUsername] = useState('');
  const [recipeFilter, setRecipeFilter] = useState('');
  const [activating, setActivating] = useState(false);

  useEffect(() => {
    if (party.venmo_username) setVenmoUsername(party.venmo_username);
  }, [party.venmo_username]);

  const handleSeed = async () => {
    setImporting(true); setImportError(''); setImportStats(null);
    try {
      const stats = await api.post<{ imported: number; skipped: number; errors: number; total_fetched: number }>('/api/seed/cocktaildb');
      setImportStats(stats);
    } catch (err: any) { setImportError(err.message); }
    setImporting(false);
  };

  const handleActivate = async () => {
    setActivating(true);
    try {
      await api.post('/api/party/activate', {
        name: partyName.trim() || null,
        menu_recipe_ids: selectedRecipeIds.size > 0 ? [...selectedRecipeIds] : null,
      });
      party.refetch();
    } catch { /* */ }
    setActivating(false);
  };

  const handleDeactivate = async () => {
    await api.post('/api/party/deactivate');
    party.refetch();
  };

  const handleVenmoSave = async () => {
    if (!venmoUsername.trim()) return;
    await api.put('/api/party/venmo', { username: venmoUsername.trim() });
  };

  const toggleRecipe = (id: number) => {
    const next = new Set(selectedRecipeIds);
    if (next.has(id)) next.delete(id); else next.add(id);
    setSelectedRecipeIds(next);
  };

  const selectAll = () => setSelectedRecipeIds(new Set(allRecipes.map(r => r.id)));
  const selectNone = () => setSelectedRecipeIds(new Set());

  const filteredRecipes = recipeFilter
    ? allRecipes.filter(r => r.name.toLowerCase().includes(recipeFilter.toLowerCase()))
    : allRecipes;

  const localIp = useLocalIp();
  const guestUrl = `http://${localIp}:8001/menu`;

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-4xl text-[var(--text-primary)] mb-10" style={{ fontFamily: "'Playfair Display', serif" }}>Settings</h1>

      {/* PARTY MODE */}
      <div className="glass-card p-8 mb-6">
        <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-5">Party Mode</h2>

        {party.active ? (
          <div>
            <div className="flex items-center gap-3 mb-4">
              <span className="w-2.5 h-2.5 rounded-full bg-[var(--gold)] animate-pulse" />
              <span className="text-[var(--gold)] font-medium">Party is live</span>
              <span className="text-[var(--text-muted)] text-sm ml-2">{party.session?.name}</span>
            </div>

            {/* Live stats */}
            {party.session?.order_counts && (
              <div className="grid grid-cols-3 gap-3 mb-6">
                {[
                  ['Pending', party.session.order_counts.pending || 0],
                  ['Making', party.session.order_counts.making || 0],
                  ['Delivered', party.session.order_counts.delivered || 0],
                ].map(([label, count]) => (
                  <div key={label as string} className="text-center p-3 rounded-xl" style={{ background: 'var(--bg-base)' }}>
                    <div className="text-2xl font-mono text-[var(--gold)]">{count as number}</div>
                    <div className="text-xs text-[var(--text-muted)] mt-1">{label as string}</div>
                  </div>
                ))}
              </div>
            )}

            {/* Guest menu link + QR code */}
            <div className="p-5 rounded-xl mb-6" style={{ background: 'var(--bg-base)', border: '1px solid var(--border)' }}>
              <p className="text-xs text-[var(--text-muted)] mb-3">Share with guests:</p>
              <div className="flex gap-5 items-start">
                {/* QR Code */}
                <div className="shrink-0 p-3 rounded-xl bg-white">
                  <QRCodeSVG value={guestUrl} size={120} bgColor="#ffffff" fgColor="#1a1a1a" level="M" />
                </div>
                {/* URL + copy */}
                <div className="flex-1 min-w-0">
                  <p className="text-xs text-[var(--text-muted)] mb-2">Or share this link:</p>
                  <code className="block text-sm text-[var(--gold)] bg-transparent py-1 break-all">{guestUrl}</code>
                  <button
                    onClick={() => navigator.clipboard.writeText(guestUrl)}
                    className="mt-3 px-4 py-2 text-xs rounded-lg cursor-pointer transition-colors"
                    style={{ background: 'var(--gold-dim)', color: 'var(--gold)', border: '1px solid var(--gold-border)' }}
                  >
                    Copy Link
                  </button>
                </div>
              </div>
            </div>

            <div className="flex gap-3">
              <button
                onClick={async () => { await api.post('/api/party/last-call'); party.refetch(); }}
                className="flex-1 py-3 rounded-xl text-sm font-medium cursor-pointer transition-all border"
                style={{ borderColor: 'var(--gold-border)', color: 'var(--gold)', background: 'var(--gold-dim)' }}
              >
                Last Call (15 min fade)
              </button>
              <button
                onClick={handleDeactivate}
                className="flex-1 py-3 rounded-xl text-sm font-medium cursor-pointer transition-all border"
                style={{ borderColor: '#ef444440', color: '#ef4444', background: 'rgba(239,68,68,0.05)' }}
              >
                End Party
              </button>
            </div>
          </div>
        ) : (
          <div>
            <p className="text-sm text-[var(--text-muted)] mb-5">
              Activate party mode to let guests order drinks from their phones.
            </p>

            {/* Session name */}
            <div className="mb-4">
              <label className="block text-xs text-[var(--text-muted)] mb-1.5">Party name (optional)</label>
              <input
                type="text"
                value={partyName}
                onChange={(e) => setPartyName(e.target.value)}
                placeholder="Friday Night Cocktails"
                className="w-full bg-[var(--bg-base)] border border-[var(--border)] rounded-xl px-4 py-2.5 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none"
              />
            </div>

            {/* Menu curation */}
            <div className="mb-5">
              <div className="flex items-center justify-between mb-2">
                <label className="text-xs text-[var(--text-muted)]">
                  Select menu ({selectedRecipeIds.size > 0 ? `${selectedRecipeIds.size} selected` : 'all recipes'})
                </label>
                <div className="flex gap-2">
                  <button onClick={selectAll} className="text-xs text-[var(--gold)] cursor-pointer">All</button>
                  <button onClick={selectNone} className="text-xs text-[var(--text-muted)] cursor-pointer">None</button>
                </div>
              </div>
              <input
                type="text"
                value={recipeFilter}
                onChange={(e) => setRecipeFilter(e.target.value)}
                placeholder="Filter recipes..."
                className="w-full bg-[var(--bg-base)] border border-[var(--border)] rounded-xl px-4 py-2 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none mb-2"
              />
              <div className="max-h-48 overflow-y-auto rounded-xl border border-[var(--border)]" style={{ background: 'var(--bg-base)' }}>
                {filteredRecipes.slice(0, 50).map((r) => (
                  <label key={r.id} className="flex items-center gap-3 px-3 py-2 hover:bg-[var(--bg-elevated)] cursor-pointer text-sm">
                    <input
                      type="checkbox"
                      checked={selectedRecipeIds.has(r.id)}
                      onChange={() => toggleRecipe(r.id)}
                      className="rounded accent-[var(--gold)]"
                    />
                    <span className="text-[var(--text-primary)] truncate">{r.name}</span>
                    <span className="text-xs text-[var(--text-muted)] ml-auto capitalize">{r.category}</span>
                  </label>
                ))}
              </div>
            </div>

            <button
              onClick={handleActivate}
              disabled={activating}
              className="w-full py-3.5 rounded-xl font-medium cursor-pointer transition-all disabled:opacity-50"
              style={{ background: 'var(--gold)', color: '#000' }}
            >
              {activating ? 'Starting...' : 'Start Party'}
            </button>
          </div>
        )}
      </div>

      {/* PARTY HISTORY */}
      <PartyHistory />

      {/* VENMO */}
      <div className="glass-card p-8 mb-6">
        <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-5">Tip Jar</h2>
        <p className="text-sm text-[var(--text-muted)] mb-4">
          Set your Venmo username to show a tip button on the guest menu.
        </p>
        <div className="flex gap-2">
          <input
            type="text"
            value={venmoUsername}
            onChange={(e) => setVenmoUsername(e.target.value)}
            placeholder="YourVenmoUsername"
            className="flex-1 bg-[var(--bg-base)] border border-[var(--border)] rounded-xl px-4 py-2.5 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none"
          />
          <button
            onClick={handleVenmoSave}
            className="px-4 py-2.5 rounded-xl text-sm font-medium cursor-pointer transition-all"
            style={{ background: 'var(--gold-dim)', color: 'var(--gold)', border: '1px solid var(--gold-border)' }}
          >
            Save
          </button>
        </div>
      </div>

      {/* DATA */}
      <div className="glass-card p-8 mb-6">
        <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-5">Data Management</h2>
        <p className="text-sm text-[var(--text-muted)] mb-5">Import cocktail recipes from TheCocktailDB.</p>
        <button onClick={handleSeed} disabled={importing}
          className="px-6 py-3 rounded-xl font-medium disabled:opacity-50 cursor-pointer transition-all"
          style={{ background: 'var(--gold-dim)', color: 'var(--gold)', border: '1px solid var(--gold-border)' }}>
          {importing ? 'Importing...' : 'Seed from TheCocktailDB'}
        </button>
        {importStats && (
          <div className="mt-5 p-4 rounded-xl" style={{ background: 'rgba(34,197,94,0.05)', border: '1px solid rgba(34,197,94,0.2)' }}>
            <p className="text-sm text-emerald-400 font-medium mb-2">Import complete</p>
            <dl className="text-xs text-[var(--text-muted)] space-y-1">
              <div className="flex justify-between"><dt>Imported</dt><dd className="font-mono text-emerald-400">{importStats.imported}</dd></div>
              <div className="flex justify-between"><dt>Skipped</dt><dd className="font-mono">{importStats.skipped}</dd></div>
            </dl>
          </div>
        )}
        {importError && <p className="mt-4 text-sm text-red-400">{importError}</p>}
      </div>

      {/* IGNORED INGREDIENTS */}
      <IgnoredIngredients />

      {/* ABOUT */}
      <div className="glass-card p-8">
        <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-5">About</h2>
        <dl className="text-sm space-y-3">
          {[['Version', '0.3.0'], ['Backend', 'FastAPI + SQLite'], ['Port', '8001']].map(([l, v]) => (
            <div key={l} className="flex justify-between"><dt className="text-[var(--text-muted)]">{l}</dt><dd className="font-mono text-xs text-[var(--text-secondary)]">{v}</dd></div>
          ))}
        </dl>
      </div>
    </div>
  );
}

interface IgnoredIngredient {
  id: number;
  name: string;
  category: string;
  parent_id: number | null;
}

function IgnoredIngredients() {
  const { data, refetch } = useApi<{ ingredients: IgnoredIngredient[]; count: number }>('/api/preferences/ignored');
  const items = data?.ingredients || [];

  const remove = async (id: number) => {
    await api.delete(`/api/preferences/ignored/${id}`);
    refetch();
  };

  return (
    <div className="glass-card p-8 mb-6">
      <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-3">Ignored Ingredients</h2>
      <p className="text-sm text-[var(--text-muted)] mb-5">
        Ingredients you'll never have. Recipes won't penalize you for missing these — they'll show as makeable. Add via the
        "ignore for me" link next to a missing ingredient on any recipe.
      </p>
      {items.length === 0 ? (
        <p className="text-xs text-[var(--text-muted)] italic">Nothing ignored yet.</p>
      ) : (
        <ul className="divide-y divide-[var(--border-subtle)]">
          {items.map((ing) => (
            <li key={ing.id} className="flex items-center justify-between py-2.5">
              <span className="text-sm text-[var(--text-secondary)]">{ing.name}</span>
              <button
                onClick={() => remove(ing.id)}
                className="text-xs text-[var(--text-muted)] hover:text-red-400 cursor-pointer"
              >
                un-ignore
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

interface PartySessionHistory {
  id: number;
  name: string;
  started_at: string;
  ended_at: string | null;
  stats: {
    total_orders: number;
    unique_guests: number;
    most_popular: string | null;
    most_popular_count: number;
    peak_hour: number | null;
    total_cancelled: number;
  } | null;
}

function PartyHistory() {
  const { data, loading } = useApi<{ sessions: PartySessionHistory[]; count: number }>('/api/party/history');
  const sessions = data?.sessions?.filter(s => s.ended_at) || []; // Only show completed sessions

  if (loading || sessions.length === 0) return null;

  const formatDate = (iso: string) => {
    const d = new Date(iso);
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  };

  const formatTime = (iso: string) => {
    const d = new Date(iso);
    return d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
  };

  const formatHour = (hour: number | null) => {
    if (hour === null) return '—';
    const ampm = hour >= 12 ? 'PM' : 'AM';
    const h = hour % 12 || 12;
    return `${h} ${ampm}`;
  };

  return (
    <div className="glass-card p-8 mb-6">
      <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-5">Party History</h2>
      <div className="space-y-4">
        {sessions.map((s) => (
          <div key={s.id} className="p-4 rounded-xl" style={{ background: 'var(--bg-base)', border: '1px solid var(--border-subtle)' }}>
            <div className="flex items-start justify-between mb-3">
              <div>
                <h3 className="text-sm font-medium text-[var(--text-primary)]">{s.name}</h3>
                <p className="text-xs text-[var(--text-muted)] mt-0.5">
                  {formatDate(s.started_at)} &middot; {formatTime(s.started_at)}
                  {s.ended_at && <span> — {formatTime(s.ended_at)}</span>}
                </p>
              </div>
            </div>
            {s.stats && (
              <div className="grid grid-cols-4 gap-3">
                <div className="text-center">
                  <div className="text-lg font-mono text-[var(--gold)]">{s.stats.total_orders}</div>
                  <div className="text-xs text-[var(--text-muted)]">Drinks</div>
                </div>
                <div className="text-center">
                  <div className="text-lg font-mono text-[var(--text-secondary)]">{s.stats.unique_guests}</div>
                  <div className="text-xs text-[var(--text-muted)]">Guests</div>
                </div>
                <div className="text-center">
                  <div className="text-sm font-medium text-[var(--text-secondary)] truncate" title={s.stats.most_popular || undefined}>
                    {s.stats.most_popular || '—'}
                  </div>
                  <div className="text-xs text-[var(--text-muted)]">Top Drink</div>
                </div>
                <div className="text-center">
                  <div className="text-lg font-mono text-[var(--text-secondary)]">{formatHour(s.stats.peak_hour)}</div>
                  <div className="text-xs text-[var(--text-muted)]">Peak</div>
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
