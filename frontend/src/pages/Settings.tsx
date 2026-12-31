import { useRef, useState } from 'react';
import InstallCard from '../components/InstallCard';
import { QRCodeSVG } from 'qrcode.react';
import type { MenuOption, Readiness } from '../types';
import { Link, useOutletContext } from 'react-router-dom';
import type { usePartyMode } from '../hooks/usePartyMode';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';
import { nextField } from '../lib/nextField';
import { hostingUrl } from '../lib/hosting';

type MenuGroup = Readiness | 'almost';
const groupFor = (recipe: MenuOption) => recipe.one_away != null ? 'almost' : recipe.availability;

export default function Settings() {
  const party = useOutletContext<ReturnType<typeof usePartyMode>>();
  const { data: recipesData, error: menuError, refetch: refreshMenu } =
    useApi<{ recipes: MenuOption[] }>('/api/party/options');
  const { data: health } = useApi<{ install_url?: string | null; local_ip: string; home_hub_available: boolean; controls_configured: boolean }>('/health');
  const allRecipes = recipesData?.recipes || [];

  const [importing, setImporting] = useState(false);
  const [importStats, setImportStats] = useState<{ imported: number; skipped: number; errors: number; total_fetched: number } | null>(null);
  const [importError, setImportError] = useState('');

  // Party controls
  const [partyName, setPartyName] = useState('');
  const [custom, setCustom] = useState<Set<number> | null>(null);
  const [group, setGroup] = useState<MenuGroup>('ready');
  const groups = { ready: 'Ready', swap: 'With swaps', review: 'Check first', almost: 'Almost ready', missing: 'Missing' };
  const ready = allRecipes.filter(r => r.ready);
  const selectedRecipeIds = custom ?? new Set(ready.map(r => r.id));
  const [editedUsername, setVenmoUsername] = useState<string | null>(null);
  const venmoUsername = editedUsername ?? party.venmo_username ?? '';
  const [actionError, setActionError] = useState('');
  const [tipMessage, setTipMessage] = useState('');
  const [savingTip, setSavingTip] = useState(false);
  const [copyMessage, setCopyMessage] = useState('');
  const [recipeFilter, setRecipeFilter] = useState('');
  const endDialog = useRef<HTMLDialogElement>(null);
  const counts = party.session?.order_counts;
  const open = (counts?.pending ?? 0) + (counts?.making ?? 0) + (counts?.ready ?? 0);
  const [activating, setActivating] = useState(false);

  const handleSeed = async () => {
    setImporting(true); setImportError(''); setImportStats(null);
    try {
      const stats = await api.post<{ imported: number; skipped: number; errors: number; total_fetched: number }>('/api/seed/cocktaildb');
      setImportStats(stats);
      refreshMenu();
    } catch (err) { setImportError(err instanceof Error ? err.message : 'Import failed'); }
    setImporting(false);
  };

  const partyAction = async (action: string, body?: unknown) => {
    setActivating(true);
    setActionError('');
    try {
      await api.post(`/api/party/${action}`, body);
      if (action.startsWith('deactivate')) {
        setCustom(null);
        setGroup('ready');
        setRecipeFilter('');
        setPartyName('');
        refreshMenu();
      }
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not update party');
    } finally {
      party.refetch();
      setActivating(false);
    }
  };

  const handleActivate = () => partyAction('activate', {
    name: partyName.trim() || null,
    menu_recipe_ids: custom ? [...custom] : null,
  });

  const handleVenmoSave = async () => {
    setSavingTip(true);
    setTipMessage('');
    try {
      await api.put('/api/party/venmo', { username: venmoUsername.trim() });
      setVenmoUsername(venmoUsername.trim());
      setTipMessage(venmoUsername.trim() ? 'Saved' : 'Tip link removed');
      party.refetch();
    } catch { setTipMessage('Unable to save. Try again.'); }
    finally { setSavingTip(false); }
  };

  const toggleRecipe = (id: number) => {
    const next = new Set(selectedRecipeIds);
    if (next.has(id)) next.delete(id); else next.add(id);
    setCustom(next);
  };

  const visibleRecipes = allRecipes.filter(r => groupFor(r) === group &&
    r.name.toLowerCase().includes(recipeFilter.trim().toLowerCase()));
  const url = new URL('/menu', window.location.origin);
  if (['localhost', '127.0.0.1', '[::1]'].includes(url.hostname) && health?.local_ip) {
    url.hostname = health.local_ip;
    if (url.protocol === 'http:') url.port = '8001';
  }
  const guestUrl = url.href;
  // HomeHub runs alongside Home Bar. The backend URL can be loopback-only.
  const hosting = hostingUrl();
  const copyLink = async () => {
    try {
      await navigator.clipboard.writeText(guestUrl);
      setCopyMessage('Copied');
    } catch {
      document.querySelector<HTMLInputElement>('#guest-link')?.select();
      setCopyMessage('Link selected. Copy it from the field above.');
    }
  };

  return (
    <div className="bar-settings max-w-2xl mx-auto">
      <h1 className="text-4xl text-[var(--text-primary)] mb-10" style={{ fontFamily: "'Playfair Display', serif" }}>Settings</h1>

      <InstallCard url={health?.install_url} />
      {/* PARTY MODE */}
      <div className="glass-card p-4 sm:p-8 mb-6">
        <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-3">Party Mode</h2>
        <Link className="bar-link" to="/plan">Plan a menu &amp; shopping list →</Link>
        {health?.home_hub_available ? (
          <div className="mb-5 text-sm text-[var(--text-muted)]">
            <p className="mb-2">{party.active
              ? 'Your menu is open. In HomeHub, choose Social for lights and music, then use Guest Access to invite guests.'
              : 'Start Party opens drink orders. HomeHub is optional for lights, music and guest Wi-Fi.'}</p>
            <a className="bar-link underline" href={hosting.href} target="_blank" rel="noopener noreferrer">
              Open HomeHub → Household ↗
            </a>
          </div>
        ) : health && <p className="mb-5 text-sm text-[var(--text-muted)]">
          Orders and timers work independently of HomeHub.
        </p>}

        {actionError && <p role="alert" className="mb-3 text-red-300">{actionError}</p>}
        {party.loading ? <p>Checking party status…</p> : party.error ?
          <button onClick={party.refetch}>Party status unavailable. Retry</button> : party.active ? (
          <div>
            <div className="flex items-center gap-3 mb-4">
              <span className="w-2.5 h-2.5 rounded-full bg-[var(--gold)] animate-pulse" />
              <span className="text-[var(--gold)] font-medium">Party is live</span>
              <span className="text-[var(--text-muted)] text-sm ml-2">{party.session?.name}</span>
            </div>

            <Link className="bar-link mb-3" to="/menu" target="_blank" rel="noreferrer">
              Preview guest menu{party.session?.menu_recipe_ids ? ' · ' + party.session.menu_recipe_ids.length + ' drinks' : ''} ↗
            </Link>
            {/* Live stats */}
            {party.session?.order_counts && (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
                {[
                  ['Pending', party.session.order_counts.pending || 0],
                  ['Making', party.session.order_counts.making || 0],
                  ['Ready', party.session.order_counts.ready || 0],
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
              <p className="text-xs text-[var(--text-muted)] mb-3">Direct menu · Trusted devices only. This link requires access to the host network.</p>
              <div className="flex flex-col sm:flex-row gap-5 items-center">
                {/* QR Code */}
                <div className="shrink-0 p-3 rounded-xl bg-white">
                  <QRCodeSVG value={guestUrl} size={120} bgColor="#ffffff" fgColor="#1a1a1a" level="M" />
                </div>
                {/* URL + copy */}
                <div className="w-full sm:flex-1 min-w-0">
                  <p className="text-xs text-[var(--text-muted)] mb-2">Or share this link:</p>
                  <input id="guest-link" aria-label="Guest menu URL" readOnly value={guestUrl}
                    className="block min-h-11 w-full text-base text-[var(--gold)] bg-transparent py-1" />
                  <span role="status" className="text-sm">{copyMessage}</span>
                  <button
                    onClick={copyLink}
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
                disabled={activating || party.refreshing || party.last_call} onClick={() => partyAction('last-call?session_id=' + party.session?.id)}
                className="flex-1 py-3 rounded-xl text-sm font-medium cursor-pointer transition-all border"
                style={{ borderColor: 'var(--gold-border)', color: 'var(--gold)', background: 'var(--gold-dim)' }}
              >
                {party.last_call ? 'Last Call in progress' : 'Last Call (15 min)'}
              </button>
              <button
                disabled={activating || party.refreshing} onClick={() => endDialog.current?.showModal()}
                className="flex-1 py-3 rounded-xl text-sm font-medium cursor-pointer transition-all border"
                style={{ borderColor: '#ef444440', color: '#ef4444', background: 'rgba(239,68,68,0.05)' }}
              >
                End Party
              </button>
              <dialog key={party.session?.id} ref={endDialog} className="cancel-dialog" aria-labelledby="end-title">
                <h2 id="end-title">End {party.session?.name}?</h2>
                <p>{open} open {open === 1 ? 'ticket' : 'tickets'}. Ending the party cancels all unfinished orders, including any that arrive now.</p>
                <p>Music and Social stay under HomeHub control.</p>
                <button className="bar-btn primary" onClick={() => endDialog.current?.close()}>Keep party open</button>
                <button className="cancel-ticket" disabled={activating || party.refreshing} onClick={() => {
                  endDialog.current?.close();
                  void partyAction('deactivate?session_id=' + party.session?.id);
                }}>End party and close orders</button>
              </dialog>
            </div>
          </div>
        ) : (
          <div onKeyDown={nextField}>

            {/* Session name */}
            <div className="mb-4">
              <label className="block text-xs text-[var(--text-muted)] mb-1.5">Party name (optional)</label>
              <input
                type="text"
                enterKeyHint="next" value={partyName}
                onChange={(e) => setPartyName(e.target.value)}
                aria-label="Party name" placeholder="Friday Night Cocktails"
                className="w-full bg-[var(--bg-base)] border border-[var(--border)] rounded-xl px-4 py-2.5 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none"
              />
            </div>

            <section className="quick-menu">
              <h3>{custom ? 'Custom menu' : 'Ready to make'} · {selectedRecipeIds.size}</h3>
              <p>{custom ? 'Select drinks across groups. Only checked drinks go on the menu.'
                : 'Cocktails and mocktails with ingredients for one serving each. We check stock again when you start.'}</p>
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <button className="bar-link" onClick={() => {
                  if (custom) setGroup('ready');
                  setCustom(custom ? null : new Set(selectedRecipeIds));
                  setRecipeFilter('');
                }}>{custom ? 'Use ready drinks' : 'Customize menu'}</button>
                {custom ? <button className="bar-link" onClick={() => setCustom(new Set())}>Clear selection</button>
                  : <button className="bar-link" onClick={refreshMenu}>Refresh stock</button>}
              </div>
              {menuError ? <button role="alert" onClick={refreshMenu}>Menu unavailable. Retry</button>
                : !recipesData ? <p>Checking stock…</p>
                : <>
                  <div className="stock-groups" role="group" aria-label="Availability">
                    {(Object.keys(groups) as MenuGroup[]).map(key =>
                      <button key={key} aria-pressed={key === group} onClick={() => setGroup(key)}>
                        {groups[key]} · {allRecipes.filter(r => groupFor(r) === key).length}
                      </button>)}
                  </div>
                  {group === 'almost' && <p>One ingredient short for one serving. Check quantities after restocking. <Link className="bar-link" to="/inventory">Open My Bar →</Link></p>}
                  {!custom && group !== 'ready' && <p>These drinks are excluded. Choose Customize menu to add them.</p>}
                  {!ready.length && group === 'ready' && <p>No drinks ready. <Link className="bar-link" to="/inventory">Check My Bar →</Link></p>}
                  <label className="bar-search">
                    <input type="search" aria-label="Filter recipes" placeholder="Find a drink" value={recipeFilter}
                      onChange={e => setRecipeFilter(e.target.value)} />
                  </label>
                  <div className="menu-options" key={group}>
                    {!visibleRecipes.length && <p>No matching drinks.</p>}
                    {visibleRecipes.map(r => <label key={r.id}>
                      {custom && <input type="checkbox" checked={selectedRecipeIds.has(r.id)} onChange={() => toggleRecipe(r.id)} />}
                      <span>{r.name}<small>{r.category === 'mocktail' ? 'Mocktail' : 'Cocktail'}{r.reasons?.map((reason, i) => <small key={i}>{reason}</small>)}</small></span>
                    </label>)}
                  </div>
                </>}
              <p className="mt-3">The menu stays fixed during the party. Use the planner to check quantities for a group.</p>
            </section>
            <button
              onClick={handleActivate}
              disabled={activating || party.refreshing || !!menuError || !selectedRecipeIds.size}
              className="w-full py-3.5 rounded-xl font-medium cursor-pointer transition-all disabled:opacity-50"
              style={{ background: 'var(--gold)', color: '#000' }}
            >
              {activating ? 'Starting...' : 'Start Party'}
            </button>
          </div>
        )}
      </div>

      {/* PARTY HISTORY */}
      <PartyHistory key={party.session?.id ?? "closed"} />

      <Pantry onChange={refreshMenu} />

      {/* VENMO */}
      <div className="glass-card p-4 sm:p-8 mb-6">
        <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-5">Tip Jar</h2>
        <p className="text-sm text-[var(--text-muted)] mb-4">
          Show a Venmo tip button on the trusted-device menu only.
        </p>
        <form className="flex gap-3" onSubmit={e => {
          e.preventDefault();
          if (!savingTip && !party.loading && !party.error) void handleVenmoSave();
        }}>
          <input
            type="text" enterKeyHint="done"
            value={venmoUsername}
            disabled={party.loading || !!party.error || savingTip}
            onChange={(e) => { setVenmoUsername(e.target.value); setTipMessage(''); }}
            aria-label="Tip username" placeholder="YourVenmoUsername"
            className="min-w-0 flex-1 bg-[var(--bg-base)] border border-[var(--border)] rounded-xl px-4 py-2.5 text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] focus:border-[var(--gold-border)] focus:outline-none"
          />
          <button
            disabled={party.loading || !!party.error || savingTip} type="submit"
            className="px-4 py-2.5 rounded-xl text-sm font-medium cursor-pointer transition-all"
            style={{ background: 'var(--gold-dim)', color: 'var(--gold)', border: '1px solid var(--gold-border)' }}
          >
            {savingTip ? 'Saving…' : 'Save'}
          </button>
        </form>
        <p className="tip-feedback" role="status">{tipMessage}</p>
      </div>

      {/* DATA */}
      <div className="glass-card p-4 sm:p-8 mb-6">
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
      <div className="glass-card p-4 sm:p-8">
        <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-5">About</h2>
        <dl className="text-sm space-y-3">
          {[['Backend', 'FastAPI + SQLite'], ['Connection', location.origin]].map(([l, v]) => (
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
  const { data, refetch, loading, error } = useApi<{ ingredients: IgnoredIngredient[]; count: number }>('/api/preferences/ignored');
  const [status, setStatus] = useState<'idle' | 'pending' | 'failed'>('idle');
  const items = data?.ingredients || [];

  const remove = async (id: number) => {
    setStatus('pending');
    try {
      await api.delete(`/api/preferences/ignored/${id}`);
      refetch();
      setStatus('idle');
    } catch { setStatus('failed'); }
  };

  return (
    <div className="glass-card p-4 sm:p-8 mb-6">
      <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-3">Ignored Ingredients</h2>
      <p className="text-sm text-[var(--text-muted)] mb-5">
        Choose “Ignore for me” on a recipe to skip a missing ingredient in suggestions.
        You’ll still see a reminder to review the recipe before making it.
      </p>
      {status === 'failed' && <p role="alert">Couldn’t update ignored ingredients. Try again.</p>}
      {error ? <button className="bar-link" onClick={refetch}>Ignored ingredients unavailable · Retry</button>
        : loading ? <p>Checking preferences…</p> : items.length === 0 ? (
        <p className="text-xs text-[var(--text-muted)] italic">Nothing ignored yet.</p>
      ) : (
        <ul className="divide-y divide-[var(--border-subtle)]">
          {items.map((ing) => (
            <li key={ing.id} className="flex items-center justify-between py-2.5">
              <span className="text-sm text-[var(--text-secondary)]">{ing.name}</span>
              <button
                onClick={() => remove(ing.id)}
                disabled={status === 'pending'}
                className="min-h-11 text-sm text-[var(--text-muted)] hover:text-red-400 cursor-pointer"
              >
                Stop ignoring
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
  const { data, loading, error, refetch } = useApi<{ sessions: PartySessionHistory[]; count: number }>('/api/party/history');
  const sessions = data?.sessions?.filter(s => s.ended_at) || []; // Only show completed sessions

  if (error) return <button className="bar-link" onClick={refetch}>Party history unavailable · Retry</button>;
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
    <div className="glass-card p-4 sm:p-8 mb-6">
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
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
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


function Pantry({ onChange }: { onChange: () => void }) {
  const path = '/api/preferences/staples';
  const { data, error, refetch, refreshing } = useApi<{ items: { name: string; enabled: boolean }[] }>(path);
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);

  async function toggle(name: string) {
    if (!data) return;
    setSaving(true);
    setFailed(false);
    try {
      await api.put(path, data.items.filter(i => i.name === name ? !i.enabled : i.enabled).map(i => i.name));
      refetch();
      onChange();
    } catch {
      setFailed(true);
    } finally {
      setSaving(false);
    }
  }

  return <section className="glass-card p-4 sm:p-8 mb-6">
    <h2 className="text-xs uppercase tracking-[0.2em] text-[var(--text-muted)] mb-3">Household staples</h2>
    <p className="text-sm mb-3">Plain water, hot or cold, and ice are always available. Check other basics to keep them available without an inventory entry. Items marked On hand in My Bar already count separately. Uncheck a staple here before tracking its quantity.</p>
    {error ? <button className="bar-link" onClick={refetch}>Pantry unavailable · Retry</button> :
      <div className="grid sm:grid-cols-2">{data?.items.map(item =>
        <label key={item.name} className="flex gap-3 items-center min-h-11 cursor-pointer">
          <input type="checkbox" className="size-5 accent-[var(--gold)]" checked={item.enabled}
            disabled={saving || refreshing} onChange={() => toggle(item.name)} />{item.name}
        </label>)}</div>}
    {failed && <p role="alert">Couldn’t save pantry choices. Try again.</p>}
  </section>;
}
