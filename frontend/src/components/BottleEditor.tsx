import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import type { Bottle, StockUnit } from '../types';
import { nextField } from '../lib/nextField';
import api from '../lib/api';

type Choice = { unit?: StockUnit; id: number; name: string; root: string; path: string; group: string };
interface Props {
  choices: Choice[];
  bottle?: Bottle;
  refill?: boolean;
  initialFilter: string;
  onClose: () => void;
  onSaved: (message: string) => void;
}

export default function BottleEditor({ choices, bottle, refill, initialFilter, onClose, onSaved }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const body = useRef<HTMLFormElement>(null);
  const keep = useRef<HTMLButtonElement>(null);
  const remove = useRef<HTMLButtonElement>(null);
  const previousScroll = useRef<number | null>(null);
  const [query, setQuery] = useState(initialFilter);
  const [ingredient, setIngredient] = useState(bottle?.ingredient_id);
  const [name, setName] = useState(bottle?.name ?? '');
  const [unit, setUnit] = useState<StockUnit>(bottle?.stock_unit ?? 'ml');
  const [percentage, setPercentage] = useState(refill ? 100 : bottle?.current_amount_pct ?? 100);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [archive, setArchive] = useState(false);
  const [choosing, setChoosing] = useState(!bottle);
  const selected = choices.find(c => c.id === ingredient);
  const term = query.trim().toLowerCase();
  const filtered = choosing ? choices.filter(c => c.path.toLowerCase().includes(term)) : [];
  const roots = Array.from(new Set(filtered.map(c => c.root)));

  useEffect(() => {
    const node = dialog.current!;
    node.showModal();
    return () => node.close();
  }, []);

  useEffect(() => {
    if (archive) {
      keep.current?.focus();
    } else if (previousScroll.current !== null) {
      body.current!.scrollTop = previousScroll.current;
      previousScroll.current = null;
      remove.current?.focus({ preventScroll: true });
    }
  }, [archive]);

  function confirmMode(active: boolean) {
    if (active) previousScroll.current = body.current!.scrollTop;
    setError('');
    setArchive(active);
  }

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || (!archive && !ingredient)) return;
    const fields = new FormData(e.currentTarget);
    const path = '/api/bottles/' + (bottle?.id ?? '');
    setBusy(true);
    setError('');
    try {
      if (archive && bottle) {
        await api.delete(path);
        onSaved(bottle.name + ' removed from My Bar.');
        return;
      }
      if (!name.trim()) throw new Error('Enter a name for this item.');
      const values = {
        name: name.trim(), ingredient_id: ingredient, brand: String(fields.get('brand')).trim() || null,
        stock_unit: unit,
        ...(unit === 'ml' ? {
          volume_ml: Number(fields.get('volume')), current_amount_pct: percentage,
          low_stock_threshold: Number(fields.get('threshold')),
        } : unit === 'on_hand' ? {} : { quantity: Number(fields.get('quantity')) }),
        notes: String(fields.get('notes')).trim() || null,
      };
      if (bottle) {
        // Editing notes while a drink is delivered must not reset the remaining stock.
        const changes = Object.fromEntries(Object.entries(values).filter(([key, value]) => bottle[key as keyof Bottle] !== value));
        if (Object.keys(changes).length) await api.put(path, changes);
      } else {
        await api.post(path, values);
      }
      onSaved(values.name + (bottle ? ' updated.' : ' added to My Bar.'));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save this item.');
      setBusy(false);
    }
  }

  return (
    <dialog ref={dialog} className="bottle-dialog" aria-labelledby="editor-title"
      onCancel={e => {
        e.preventDefault();
        if (busy) return;
        if (archive) confirmMode(false);
        else onClose();
      }}>
      <header>
        <h2 id="editor-title">{archive ? 'Remove from My Bar?' : choosing ? 'Choose an ingredient' : refill ? 'Restock' : bottle ? 'Edit item' : 'Add item'}</h2>
        {!archive && <>
          {bottle && !choosing && <button ref={remove} className="editor-remove" type="button" disabled={busy}
            aria-label="Remove from My Bar" onClick={() => confirmMode(true)}>Remove</button>}
          <button type="button" autoFocus className="bar-link" disabled={busy} onClick={onClose}>Close</button>
        </>}
      </header>
      {archive && bottle && <form className="editor-body editor-confirm" onSubmit={submit}>
        <p>Remove <strong>{bottle.name}</strong> from active stock? Recipes will stay in your collection.</p>
        {error && <p role="alert">{error}</p>}
        <button ref={keep} type="button" className="bar-btn primary" disabled={busy} onClick={() => confirmMode(false)}>Keep item</button>
        <button className="bar-btn editor-remove" type="submit" disabled={busy}>{busy ? 'Removing…' : 'Confirm removal'}</button>
      </form>}
      {choosing && <div className="editor-body">
        <label className="bar-search">
          <input type="search" placeholder="Find an ingredient" aria-label="Find an ingredient"
            value={query} onChange={e => setQuery(e.target.value)} />
        </label>
        {ingredient && <button className="bar-link" onClick={() => setChoosing(false)}>← Keep current ingredient</button>}
        {!filtered.length && <p>No ingredients found. <button className="bar-link" onClick={() => setQuery('')}>Show all</button></p>}
        {roots.map(root => <details key={root} open={!!query.trim() || roots.length === 1}>
          <summary>{root}</summary>
          {filtered.filter(c => c.root === root).map(item =>
            <button key={item.id} className="ingredient-choice" onClick={() => {
              if (!name || name === selected?.name) setName(item.name);
              if (ingredient !== item.id) setUnit(item.unit ?? (item.group === 'Garnishes' ? 'on_hand' : 'ml'));
              setIngredient(item.id);
              setChoosing(false);
            }}>
              <strong>{item.name}</strong><small>{item.path}</small>
            </button>)}
        </details>)}
      </div>}
      <form ref={body} id="bottle-fields" className="editor-body" onKeyDown={nextField} onSubmit={submit} hidden={choosing || archive}>
        <fieldset disabled={busy}>
          <button className="ingredient-choice" type="button" onClick={() => setChoosing(true)}>
            <strong>{selected?.path ?? bottle?.ingredient_name}</strong><small>Change ingredient ›</small>
          </button>
          <label>Item name<input enterKeyHint="next" required value={name} onChange={e => setName(e.target.value)} /></label>
          <label>Brand<input enterKeyHint="next" name="brand" defaultValue={bottle?.brand ?? ''} /></label>
          <label>Track by
            <select value={unit} onChange={e => setUnit(e.target.value as StockUnit)}>
              <option value="on_hand">On hand · no amount needed</option>
              <option value="count">Count</option>
              <option value="g">Weight (g)</option>
              <option value="ml">Volume (ml)</option>
            </select>
          </label>
          {unit === 'on_hand' ? <p className="text-sm mt-3">Always available until removed from My Bar. No deductions or low-stock alerts.</p> :
            unit !== 'ml' ? <>
              <label>{unit === 'count' ? 'How many are left?' : 'Weight left (g)'}
                <input key={unit} enterKeyHint="next" name="quantity" type="number" step="any" min="0" required
                  defaultValue={unit === bottle?.stock_unit && !refill ? bottle.quantity ?? '' : ''} />
              </label>
              <p className="text-sm mt-3">Only matching units are deducted. Choose On hand if you don’t know the amount.</p>
            </> : <>
          <div className="editor-pair">
            <label>Size (ml)<input enterKeyHint="next" name="volume" type="number" required min={1} defaultValue={bottle?.volume_ml ?? 750} /></label>
            <label>Low alert (%)<input enterKeyHint="next" name="threshold" type="number" required min={0} max={100} defaultValue={bottle?.low_stock_threshold ?? 20} /></label>
          </div>
          <label>Remaining · {percentage}%
            <input type="range" min="0" max="100" aria-label="Remaining stock" value={percentage}
              onChange={e => setPercentage(Number(e.target.value))} />
          </label>
          <div className="stock-preset">
            {[0, 25, 50, 75, 100].map(n => <button key={n} type="button" aria-pressed={percentage === n}
              onClick={() => setPercentage(n)}>{n === 0 ? 'Empty' : n === 100 ? 'Full' : n + '%'}</button>)}
          </div>
          </>}
          <label>Notes<textarea name="notes" rows={2} defaultValue={bottle?.notes ?? ''} placeholder="Tasting notes or date opened" /></label>
        </fieldset>
      </form>
      {!choosing && !archive && <footer>
        {error && <p role="alert">{error}</p>}
        <button className="bar-btn primary" type="submit" form="bottle-fields" disabled={busy}>
          {busy ? 'Saving…' : bottle ? 'Save changes' : 'Add to My Bar'}
        </button>
      </footer>}
    </dialog>
  );
}
