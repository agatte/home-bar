import { useEffect, useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import { useApi } from '../hooks/useApi';
import type { usePartyMode } from '../hooks/usePartyMode';
import { useShopping } from '../hooks/useShopping';
import api from '../lib/api';
import { nextField } from '../lib/nextField';
import { hostingUrl } from '../lib/hosting';
import '../planner.css';

import type { MenuOption as Recipe } from '../types';
const groups = { ready: 'Ready for one', swap: 'With swap', review: 'Check first', missing: 'Missing' };
type Plan = { name: string; version: number; guests: number; rounds: number;
  drinks: { id: number; servings: number | null }[] };
type Item = { id: number; name: string };
type Report = {
  total: number; servings: Record<number, number>; incomplete: string[];
  ingredients: (Item & { unit: string; need: number; short: number })[];
  manual: (Item & { kind: string; amount: number | null; unit: string; stocked: boolean })[];
};
const path = '/api/party/plan';
const initial: Plan = { name: '', version: 0, guests: 8, rounds: 2, drinks: [] };
const measure = (amount: number, unit: string) => unit === 'count' ? Number(amount.toFixed(2)) + ' items' : Math.ceil(amount - 1e-7) + ' ' + unit;
const valid = (n: number, max: number) => Number.isInteger(n) && n >= 1 && n <= max;

export default function PartyPlanner() {
  const draft = useApi<{ plan: Plan | null }>(path);
  const options = useApi<{ recipes: Recipe[] }>('/api/party/options');
  if (draft.error || options.error) return <button className="bar-link" onClick={() => {
    draft.refetch(); options.refetch();
  }}>Plan unavailable · Retry</button>;
  if (!draft.data || !options.data) return <p>Opening the planner…</p>;
  return <Editor saved={draft.data.plan} recipes={options.data.recipes} />;
}

function Editor({ saved, recipes }: { saved: Plan | null; recipes: Recipe[] }) {
  const party = useOutletContext<ReturnType<typeof usePartyMode>>();
  const { data: health } = useApi<{ home_hub_available: boolean }>('/health');
  const [incoming] = useState(() => Number(new URLSearchParams(location.hash.slice(1)).get('guests')));
  const [plan, setPlan] = useState<Plan>(() => saved ?? { ...initial, guests: valid(incoming, 500) ? incoming : initial.guests });
  const [dirty, setDirty] = useState(!saved);
  const [search, setSearch] = useState('');
  const [mocktails, setMocktails] = useState(false);
  const [busy, setBusy] = useState(false);
  const [issue, setIssue] = useState('');
  const [started, setStarted] = useState<number | null>(null);
  const [revision, refresh] = useState(0);
  const [result, setResult] = useState<{ plan: Plan; revision: number; report?: Report; error?: string }>();
  const current = result?.plan === plan && result.revision === revision ? result : null;
  const report = current?.report;
  const goal = plan.guests * plan.rounds;
  const ready = valid(plan.guests, 500) && valid(plan.rounds, 20) &&
    plan.drinks.every(d => d.servings === null || valid(d.servings, 10000));
  const updating = !!plan.drinks.length && ready && !current;
  const display = report ?? (updating ? result?.report : undefined);
  const choices = recipes.filter(r => (!mocktails || r.category === 'mocktail') &&
    r.name.toLowerCase().includes(search.trim().toLowerCase()) && !plan.drinks.some(d => d.id === r.id))
    .sort((a, b) => Object.keys(groups).indexOf(a.availability) - Object.keys(groups).indexOf(b.availability));
  const live = party.active;

  useEffect(() => {
    if (!ready || !plan.drinks.length) return;
    let cancelled = false;
    const timer = setTimeout(() => {
      api.post<Report>(path + '/preview', plan).then(report => {
        if (!cancelled) setResult({ plan, revision, report });
      }).catch(e => {
        if (!cancelled) setResult({ plan, revision, error: e.message || 'Inventory unavailable.' });
      });
    }, 180);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [plan, ready, revision]);

  function edit(change: Partial<Plan>) {
    setPlan({ ...plan, ...change });
    setDirty(true);
    setIssue('');
  }

  async function commit() {
    if (!report || busy) return;
    setBusy(true);
    setIssue('');
    try {
      if (dirty) {
        const updated = await api.put<Plan>(path, plan);
        setPlan(updated);
        setDirty(false);
        if (location.hash.startsWith('#guests=')) history.replaceState(history.state, '', location.pathname);
      } else {
        const opened = await api.post<{ session: { id: number } }>(path + '/start?version=' + plan.version);
        setStarted(opened.session.id);
        party.refetch();
        window.scrollTo(0, 0);
      }
    } catch (e) {
      setIssue(e instanceof Error ? e.message : 'Check the saved plan before retrying.');
      party.refetch();
    } finally { setBusy(false); }
  }

  return <div className="planner" onKeyDown={nextField}>
    <header>
      <div className="bar-label">Hosting · Party planner</div>
      <h1>Plan a party</h1>
      <p>Set a headcount, build your menu and check the bar.</p>
    </header>
    {!live && !plan.drinks.length && <Link className="bar-link" to="/settings">Skip planning · Open a menu from My Bar →</Link>}
    {live && <div className="plan-card" role="status">
      <h2>{started === party.session?.id ? 'Your menu is live' : 'A party is open'}</h2>
      <p>Editing this plan leaves the live menu unchanged.</p>
      <div className="plan-row"><Link className="bar-link" to="/orders">View orders →</Link>
        <Link className="bar-link" to="/settings">Party settings →</Link>
        {health?.home_hub_available && <a className="bar-link" target="_blank" rel="noreferrer" href={hostingUrl().href}>HomeHub · Social &amp; invitations ↗</a>}
      </div>
    </div>}
    <fieldset disabled={busy} className="plan-card plan-basics">
      <label>Party name<input enterKeyHint="next" placeholder="Friday night" value={plan.name} maxLength={80} onChange={e => edit({ name: e.target.value })} /></label>
      <label>Guests<input enterKeyHint="next" type="number" min={1} max={500} inputMode="numeric" value={plan.guests || ''} onChange={e => edit({ guests: Number(e.target.value) })} /></label>
      <label>Drinks per guest<input enterKeyHint="next" type="number" min={1} max={20} inputMode="numeric" value={plan.rounds || ''} onChange={e => edit({ rounds: Number(e.target.value) })} /></label>
      <div><small>Target</small><b>{ready ? goal : '—'} drinks</b></div>
    </fieldset>
    {display && <a className="bar-link plan-jump" href="#supplies">Shopping list · {updating ? "Updating…" : display.total + " servings"} ↓</a>}
    {saved && valid(incoming, 500) && incoming !== plan.guests && location.hash &&
      <button className="bar-link" disabled={busy} onClick={() => edit({ guests: incoming })}>Use HomeHub count · {incoming} guests</button>}
    {!ready && <p role="alert">Use whole numbers. Choose 1–500 guests, 1–20 drinks each and 1–10,000 servings per drink.</p>}
    <div className="plan-grid">
      <fieldset className="plan-card" disabled={busy}>
        <h2>On the menu <em>{plan.drinks.length}</em></h2>
        <p>Servings split evenly. Enter a number to fix a drink’s share, or clear it to split automatically.</p>
        {plan.drinks.map(d => {
          const recipe = recipes.find(r => r.id === d.id);
          const name = recipe?.name ?? 'Unavailable drink';
          return <div className="plan-drink" key={d.id}>
            <div><h3>{name}</h3><small>{recipe?.category} · {d.servings === null ? 'Auto' : 'Fixed'}</small></div>
            <input enterKeyHint="next" type="number" min={1} max={10000} inputMode="numeric" aria-label={name + ' servings'}
              placeholder={String(display?.servings[d.id] ?? '…')} value={d.servings ?? ''}
              onChange={e => edit({ drinks: plan.drinks.map(item => item === d ?
                { ...item, servings: e.target.value === '' ? null : Number(e.target.value) } : item) })} />
            <button aria-label={'Remove ' + name} onClick={() => edit({ drinks: plan.drinks.filter(item => item !== d) })}>×</button>
          </div>;
        })}
        {display && display.total !== goal && <p className={updating ? 'invisible' : ''} role="status">{display.total} planned · {Math.abs(display.total - goal)} {display.total > goal ? 'over' : 'under'} target. Each automatic drink gets at least one serving.</p>}
        <div className="plan-find"><input type="search" aria-label="Find drinks" placeholder="Find drinks…" value={search} onChange={e => setSearch(e.target.value)} />
          <button className="bar-btn" aria-pressed={mocktails} onClick={() => setMocktails(!mocktails)}>Mocktails</button></div>
        <div className="plan-choices">
          {choices.map(r => <button key={r.id} aria-label={'Add ' + r.name} disabled={plan.drinks.length >= 100}
            onClick={() => edit({ drinks: [...plan.drinks, { id: r.id, servings: null }] })}>
            <span>{r.name}<small>{r.category} · {r.one_away != null ? "Almost ready" : groups[r.availability]}</small>{r.reasons?.map((reason, i) => <small key={i}>{reason}</small>)}</span><em>＋</em></button>)}
          {!choices.length && <p>{recipes.length ? 'No more matching drinks.' : 'Add recipes in Settings to begin.'}</p>}
        </div>
        {plan.drinks.length >= 100 && <p>Menu limit reached · 100 drinks</p>}
      </fieldset>
      <section className="plan-card" id="supplies">
        <div className="plan-row"><h2>Shopping list</h2>
          <button className="bar-link" disabled={updating} onClick={() => refresh(n => n + 1)}>{updating ? 'Updating…' : 'Refresh stock'}</button></div>
        {!plan.drinks.length ? <p>Add a drink to see ingredient totals and what to buy.</p>
          : current?.error ? <p role="alert">{current.error} <button className="bar-link" onClick={() => refresh(n => n + 1)}>Retry</button></p>
          : display ? <div className="plan-report" aria-busy={updating} inert={updating}><Supplies report={display} /></div> : ready && <p role="status">Checking inventory…</p>}
      </section>
    </div>
    <footer className="plan-card">
      <div><h2>{dirty ? 'Save your plan' : 'Plan saved'}</h2>
        <p>{dirty ? 'One shared plan across your devices. Saving leaves stock and orders untouched.'
          : 'Start this menu to open orders for these drinks. Social in HomeHub is optional. Servings are estimates, not order limits.'}</p>
        {issue && <p role="alert">{issue}</p>}
        {party.error && <button className="bar-link" onClick={party.refetch}>Party status unavailable · Retry</button>}
      </div>
      <button className="bar-btn primary" disabled={!report || busy || (!dirty && (live || !!party.error || party.loading || party.refreshing))}
        onClick={commit}>{busy ? 'Working…' : dirty ? 'Save plan' : live ? 'Bar open' : 'Start this menu'}</button>
    </footer>
  </div>;
}

function Supplies({ report }: { report: Report }) {
  const shopping = useShopping();
  const gaps = report.ingredients.filter(i => i.short > 0);
  function toggle(item: Item) {
    const added = shopping.items.some(i => i.id === item.id);
    return <button className="bar-link" disabled={shopping.busy || shopping.loading || !!shopping.error}
      aria-label={(added ? 'Check off ' : 'Save ') + item.name} onClick={() => shopping.change(item.id, !added)}>
      {added ? 'Saved ✓' : '+ Save'}</button>;
  }
  return <>
    <div className="plan-total" role="status">{report.total} servings · {gaps.length} measured {gaps.length === 1 ? 'shortage' : 'shortages'}</div>
    {report.incomplete.map(name => <p role="alert" key={name}>{name} has no ingredient details. Check the recipe.</p>)}
    {gaps.map(i => <div className="plan-row supply" key={i.id + i.unit}>
      <div><b>{i.name}</b><small>Buy {measure(i.short, i.unit)} more</small></div>{toggle(i)}
    </div>)}
    {!!report.manual.length && <>
      <h3>Check by hand</h3>
      {report.manual.map((i, idx) => <div className="plan-row supply" key={idx}>
        <div>{i.name}<small>{i.kind} · {i.amount === null ? 'Quantity unknown' : Number(i.amount.toFixed(3))} {i.unit} · {i.stocked ? 'On file' : 'No stock recorded'}</small></div>
        {toggle(i)}
      </div>)}
    </>}
    {(shopping.error || shopping.failure) && <p role="alert">Shopping list unavailable. <button onClick={shopping.refetch}>Retry</button></p>}
    {(!!gaps.length || !!report.manual.length) && <p>Save ingredients to Discover’s shopping list. Tap Saved to check off. Quantities stay here.</p>}
    {!!report.ingredients.length && <>
      <h3>Ingredient totals</h3>
      <p>Weights and volumes round up to whole grams and ml.</p>
      {report.ingredients.map(i => <div className="plan-row supply" key={i.id + i.unit}>
        <span>{i.name}<small>{measure(i.need - i.short, i.unit)} from stock</small></span><b>{measure(i.need, i.unit)}</b>
      </div>)}
    </>}
  </>;
}
