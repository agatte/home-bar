import { useEffect, useRef, useState } from 'react';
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
type Plan = { estimate: boolean; name: string; version: number; guests: number; rounds: number;
  drinks: { id: number; servings: number | null }[] };
type Item = { drinks: string[]; id: number; name: string };
type Report = {
  total: number; servings: Record<number, number>; incomplete: string[];
  ingredients: (Item & { unit: string; need: number; short: number; package: { size: number; count: number } | null })[];
  manual: (Item & { kind: string; amount: number | null; unit: string; stocked: boolean })[];
};
const path = '/api/party/plan';
const initial: Plan = { estimate: false, name: '', version: 0, guests: 8, rounds: 2, drinks: [] };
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

function Editor({ saved, recipes: original }: { saved: Plan | null; recipes: Recipe[] }) {
  const party = useOutletContext<ReturnType<typeof usePartyMode>>();
  const { data: health } = useApi<{ home_hub_available: boolean }>('/health');
  const [incoming] = useState(() => Number(new URLSearchParams(location.hash.slice(1)).get('guests')));
  const [recipes, setRecipes] = useState(original);
  const available = recipes.filter(r => r.ready);
  function fresh(version: number): Plan {
    return { ...initial, version, guests: valid(incoming, 500) ? incoming : initial.guests,
      drinks: available.map(r => ({ id: r.id, servings: null })) };
  }
  const [plan, setPlan] = useState<Plan>(() => saved ? { ...saved, estimate: saved.estimate ?? true } : fresh(0));
  const [expanded, setExpanded] = useState(false);
  const [dirty, setDirty] = useState(!saved);
  const [busy, setBusy] = useState(false);
  const [issue, setIssue] = useState('');
  const [notice, setNotice] = useState('');
  const [revision, refresh] = useState(0);
  const [started, setStarted] = useState<number | null>(null);
  const [result, setResult] = useState<{ plan: Plan; revision: number; report?: Report; error?: string }>();
  const confirm = useRef<HTMLDialogElement>(null);
  const reset = useRef<HTMLDialogElement>(null);
  const current = result?.plan === plan && result.revision === revision ? result : null;
  const report = current?.report;
  const goal = plan.guests * plan.rounds;
  const ready = valid(plan.guests, 500) && (!plan.estimate || (valid(plan.rounds, 20) &&
    plan.drinks.every(d => d.servings === null || valid(d.servings, 10000))));
  const updating = !!plan.drinks.length && plan.drinks.length <= 1000 && ready && !current;
  const display = report ?? (updating ? result?.report : undefined);
  const selected = new Set(plan.drinks.map(d => d.id));
  const byId = new Map(recipes.map(r => [r.id, r]));
  const other = recipes.filter(r => !selected.has(r.id));
  const attention = plan.drinks.filter(d => !byId.get(d.id)?.ready);
  const missing = attention.filter(d => byId.get(d.id)?.availability === 'missing');
  const live = party.active;
  const blocked = live || !!party.error || party.loading || party.refreshing;

  useEffect(() => {
    if (!ready || !plan.drinks.length || plan.drinks.length > 1000) return;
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
    setNotice('');
  }

  function add(items: Recipe[]) {
    edit({ drinks: [...plan.drinks, ...items.filter(r => !selected.has(r.id)).map(r => ({ id: r.id, servings: null }))] });
  }

  async function stock(review: boolean) {
    setBusy(true);
    setIssue('');
    try {
      const data = await api.get<{ recipes: Recipe[] }>('/api/party/options');
      setRecipes(data.recipes);
      refresh(n => n + 1);
      setNotice(review ? '' : 'Stock updated. Your selections are unchanged.');
      if (review) confirm.current?.showModal();
    } catch {
      setIssue('Could not refresh stock. Check your connection and try again.');
    } finally { setBusy(false); }
  }

  async function commit(start: boolean) {
    if (!report || busy || (start && blocked)) return;
    confirm.current?.close();
    setBusy(true);
    setIssue('');
    try {
      const updated = dirty ? await api.put<Plan>(path, plan) : plan;
      if (dirty) {
        setPlan(updated);
        setDirty(false);
        setNotice('Saved. Reopen Host a party on your phone or desktop to continue.');
        if (location.hash.startsWith('#guests=')) history.replaceState(history.state, '', location.pathname);
      }
      if (start) {
        const opened = await api.post<{ session: { id: number } }>(path + '/start?version=' + updated.version);
        setStarted(opened.session.id);
        setNotice('');
        window.scrollTo(0, 0);
      }
    } catch (e) {
      setIssue(e instanceof Error ? e.message : 'Check the saved plan before retrying.');
    } finally {
      if (start) party.refetch();
      setBusy(false);
    }
  }

  if (live || (started && (party.refreshing || party.error))) return <div className="planner">
    <header><div className="bar-label">Hosting</div><h1>{party.session?.name || 'Your party'}</h1>
      <p>{party.error ? 'Check party status in Settings.' : 'Your menu is live. Guests can place orders now.'}</p></header>
    <section className="plan-card">
      <h2>Host your guests</h2>
      <p>Use HomeHub for Social, lights, music and guest Wi-Fi invitations.</p>
      <div className="plan-row">
        <Link className="bar-btn primary" to="/orders">View orders →</Link>
        {health?.home_hub_available && <a className="bar-link" target="_blank" rel="noreferrer" href={hostingUrl().href}>HomeHub · Social &amp; invitations ↗</a>}
        <Link className="bar-link" to="/settings">Party settings &amp; closing →</Link>
      </div>
    </section>
  </div>;

  const gaps = display?.ingredients.filter(i => i.short > 0) ?? [];
  return <div className="planner">
    <header><div className="bar-label">Hosting · {dirty ? 'Planning' : 'Saved for later'}</div>
      <h1>Host a party</h1><p>Choose your drinks now. Open the bar when you’re ready.</p></header>
    <fieldset disabled={busy} onKeyDown={nextField} className="plan-card plan-basics">
      <label>Party name<input enterKeyHint="next" placeholder="Friday night" value={plan.name} maxLength={80} onChange={e => edit({ name: e.target.value })} /></label>
      <label>Guests<input type="number" min={1} max={500} inputMode="numeric" value={plan.guests || ''} onChange={e => edit({ guests: Number(e.target.value) })} /></label>
      <button className="bar-link" onClick={() => reset.current?.showModal()}>New party</button>
      {valid(incoming, 500) && incoming !== plan.guests && location.hash.startsWith('#guests=') &&
        <button className="bar-link" onClick={() => edit({ guests: incoming })}>Use HomeHub count · {incoming} guests</button>}
    </fieldset>
    <dialog className="cancel-dialog" ref={reset} aria-label="New party">
      <h2>Plan a new party?</h2><p>This clears unsaved edits and selects all ready drinks. Your previous plan is replaced only when you save or start.</p>
      <button className="bar-btn" onClick={() => reset.current?.close()}>Keep editing</button>
      <button className="bar-link" onClick={() => { reset.current?.close(); edit(fresh(plan.version)); }}>New party from inventory</button>
    </dialog>
    <div className="plan-grid">
      <fieldset className="plan-card" disabled={busy}>
        <div className="plan-row"><h2>Your menu <em>{selected.size}</em></h2>
          <button className="bar-link" onClick={() => stock(false)}>Refresh from inventory</button></div>
        <div className="plan-total">{selected.size - attention.length} ready for one serving each{attention.length > 0 && <em> · {attention.length} to check</em>}</div>
        <p>New parties include all ready cocktails and mocktails. Refresh checks stock and keeps your choices.</p>
        <div className="plan-row">
          <button className="bar-link" disabled={!other.some(r => r.ready)} onClick={() => add(available)}>Select all ready ({available.length})</button>
          <button className="bar-link" disabled={!selected.size} onClick={() => edit({ drinks: [] })}>Deselect all</button>
        </div>
        {!selected.size && <p>Choose at least one drink. Browse recipes to plan ahead, or <Link className="bar-link" to="/inventory">check My Bar →</Link></p>}
        {(expanded || selected.size <= 6 ? plan.drinks : [...attention, ...plan.drinks.filter(d => byId.get(d.id)?.ready)].slice(0, 6)).map(d => {
          const r = byId.get(d.id);
          const name = r?.name || 'Unavailable recipe';
          return <div className="plan-drink" key={d.id}>
            <div><h3>{name}</h3><small>{r?.category} · <span className={r?.ready ? 'stocked' : 'check'}>{r ? groups[r.availability] : 'Remove from menu'}</span></small>
              {r?.reasons?.map(reason => <small key={reason}>{reason}</small>)}</div>
            <button aria-label={'Remove ' + name} onClick={() => edit({ drinks: plan.drinks.filter(item => item !== d) })}>×</button>
          </div>;
        })}
        {selected.size > 6 && <button className="bar-link" onClick={() => setExpanded(!expanded)}>
          {expanded ? 'Show fewer drinks' : 'Show all ' + selected.size + ' selected drinks'}</button>}
        <Browse recipes={other} add={add} />
      </fieldset>
      <div className="plan-side">
        <fieldset className="plan-card" disabled={busy}>
          <label className="estimate"><input type="checkbox" checked={plan.estimate} onChange={e => edit({
            estimate: e.target.checked, rounds: valid(plan.rounds, 20) ? plan.rounds : 2,
            drinks: plan.drinks.map(d => d.servings !== null && !valid(d.servings, 10000) ? { ...d, servings: null } : d)
          })} />Estimate supplies</label>
          {!plan.estimate ? <p>Shopping for one of each drink. Turn this on to plan for your guest count.</p> : <>
            <label>Drinks per guest<input type="number" min={1} max={20} inputMode="numeric" value={plan.rounds || ''} onChange={e => edit({ rounds: Number(e.target.value) })} /></label>
            <p>Target · {goal} drinks. Set expected servings for popular drinks. Blank fields share the rest, with at least one each. Guests can order freely.</p>
            {plan.drinks.map(d => {
              const name = byId.get(d.id)?.name || 'Unavailable recipe';
              return <label className="portion" key={d.id}>{name}
                <input aria-label={name + ' servings'} type="number" min={1} max={10000} inputMode="numeric"
                  placeholder={String(display?.servings[d.id] ?? 'Auto')} value={d.servings ?? ''}
                  onChange={e => edit({ drinks: plan.drinks.map(item => item === d ? { ...d, servings: e.target.value === '' ? null : Number(e.target.value) } : item) })} /></label>;
            })}
            {report && goal !== report.total && <p role="status">{report.total} planned · {Math.abs(goal - report.total)} {goal < report.total ? 'over' : 'under'} target</p>}
          </>}
        </fieldset>
        <section className="plan-card">
          <h2>Shopping list</h2>
          {!selected.size ? <p>Add drinks to check your stock.</p>
            : current?.error ? <p role="alert">{current.error} <button className="bar-link" onClick={() => refresh(n => n + 1)}>Retry</button></p>
            : display ? <div className="plan-report" aria-busy={updating} inert={updating}><Supplies report={display} /></div>
            : <p>{ready ? 'Checking inventory…' : 'Check the quantities to continue.'}</p>}
        </section>
      </div>
    </div>
    <footer className="plan-card">
      <div><h2>{dirty ? 'Ready when you are' : 'Party saved'}</h2>
        <p>Saving keeps one plan on your phone and desktop. The bar stays closed until you start.</p>
        {!ready && <p role="alert">Use whole numbers. Choose 1–500 guests, 1–20 drinks each and 1–10,000 servings per drink.</p>}
        {plan.drinks.length > 1000 && <p role="alert">Choose up to 1,000 drinks.</p>}
        {notice && <p role="status">{notice}</p>}
        {issue && <p role="alert">{issue}</p>}
        {party.error && <button className="bar-link" onClick={party.refetch}>Party status unavailable · Retry</button>}
      </div>
      <div className="plan-actions">
        <button className="bar-btn" disabled={!report || busy || !dirty} onClick={() => commit(false)}>{dirty ? 'Save for later' : 'Saved ✓'}</button>
        <button className="bar-btn primary" disabled={!report || busy || blocked} onClick={() => stock(true)}>Start party</button>
      </div>
    </footer>
    <dialog ref={confirm} className="cancel-dialog" aria-label="Review menu">
      <h2>Open the bar?</h2>
      <p>This saves your plan and opens ordering for all {selected.size} drinks. Start Social in HomeHub afterwards.</p>
      {attention.length > 0 && <p className="check">Check before serving · {attention.map(d => byId.get(d.id)?.name).join(', ')}</p>}
      {report && gaps.length > 0 && <p className="check">Short for planned servings · {gaps.map(i => i.name).join(', ')}</p>}
      {current?.error && <p role="alert">{current.error}</p>}
      <button className="bar-btn" onClick={() => confirm.current?.close()}>Back to plan</button>
      <button className="bar-btn primary" disabled={!report || busy || blocked} onClick={() => commit(true)}>
        {updating ? 'Checking stock…' : missing.length ? 'Include missing drinks and open' : 'Open ordering'}</button>
    </dialog>
  </div>;
}

function Browse({ recipes, add }: { recipes: Recipe[]; add: (items: Recipe[]) => void }) {
  const [search, setSearch] = useState('');
  const [mocktails, setMocktails] = useState(false);
  const [limit, setLimit] = useState(8);
  const choices = recipes.filter(r => (!mocktails || r.category === 'mocktail') &&
    r.name.toLowerCase().includes(search.trim().toLowerCase()))
    .sort((a, b) => Object.keys(groups).indexOf(a.availability) - Object.keys(groups).indexOf(b.availability));
  function list(items: Recipe[]) {
    return <div className="plan-choices">
      {items.slice(0, limit).map(r => <button key={r.id} aria-label={'Add ' + r.name} onClick={() => add([r])}>
        <span>{r.name}<small>{r.category} · {groups[r.availability]}</small>
          {r.reasons?.map(reason => <small key={reason}>{reason}</small>)}</span><em>＋</em>
      </button>)}
      {!items.length && <p>No more matching drinks.</p>}
      {items.length > limit && <button className="bar-link" onClick={() => setLimit(limit + 8)}>Show more · {items.length - limit} left</button>}
    </div>;
  }
  const almost = recipes.filter(r => r.one_away != null);
  return <>
    {!!almost.length && <details><summary>Almost ready · {almost.length}</summary>{list(almost)}</details>}
    <details><summary>Browse all recipes</summary>
      <div className="plan-find"><input type="search" aria-label="Find drinks" placeholder="Find drinks…" value={search} onChange={e => { setSearch(e.target.value); setLimit(8); }} />
        <button className="bar-btn" aria-pressed={mocktails} onClick={() => { setMocktails(!mocktails); setLimit(8); }}>Mocktails</button></div>
      {list(choices)}
    </details>
  </>;
}

function purchase(item: Report['ingredients'][number]) {
  const pack = item.package;
  if (!pack) return 'Choose a pack covering at least ' + measure(item.short, item.unit);
  if (item.unit === 'count') return pack.count + (pack.count === 1 ? ' item' : ' items');
  const noun = item.unit === 'ml' ? 'bottle' : 'pack';
  return pack.count + ' × ' + measure(pack.size, item.unit) + ' ' + noun + (pack.count > 1 ? 's' : '');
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
    <div className="plan-total" role="status">{report.total} {report.total === 1 ? 'serving' : 'servings'} · {gaps.length ? gaps.length + ' to buy' : 'No measured shortages'}</div>
    {report.incomplete.map(name => <p role="alert" key={name}>{name} has no ingredient details. Check the recipe.</p>)}
    {!!gaps.length && <p>Suggested sizes only. Choose what’s available at the store.</p>}
    {gaps.map(i => <div className="plan-row supply" key={i.id + i.unit}>
      <div><b>{i.name}</b><div className="check">{purchase(i)}</div>
        <small>Short by {measure(i.short, i.unit)} · {i.drinks.join(', ')}</small></div>{toggle(i)}
    </div>)}
    {!!report.manual.length && <details open><summary>Check by hand · {report.manual.length}</summary>
      {report.manual.map((i, idx) => <div className="plan-row supply" key={idx}>
        <div><b>{i.name}</b><small>{i.kind} · {i.amount === null ? 'Quantity unknown' : Number(i.amount.toFixed(3))} {i.unit} · {i.stocked ? 'On file' : 'No stock recorded'}</small>
          <small>{i.drinks.join(', ')}</small></div>{toggle(i)}
      </div>)}
    </details>}
    {(shopping.error || shopping.failure) && <p role="alert">Shopping list unavailable. <button onClick={shopping.refetch}>Retry</button></p>}
    {(!!gaps.length || !!report.manual.length) && <p>Save items to Discover’s shopping list. Tap Saved to check off. Quantities stay here.</p>}
    {!!report.ingredients.length && <details><summary>Ingredient totals</summary>
      {report.ingredients.map(i => <div className="plan-row supply" key={i.id + i.unit}>
        <span>{i.name}<small>{measure(i.need - i.short, i.unit)} from stock</small></span><b>{measure(i.need, i.unit)}</b>
      </div>)}
    </details>}
  </>;
}
