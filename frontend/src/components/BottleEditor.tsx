import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import type { Bottle } from '../types';
import api from '../lib/api';

type Choice = { id: number; name: string; root: string; path: string; group: string };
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
  const [query, setQuery] = useState(initialFilter);
  const [ingredient, setIngredient] = useState(bottle?.ingredient_id);
  const [name, setName] = useState(bottle?.name ?? '');
  const [percentage, setPercentage] = useState(refill ? 100 : bottle?.current_amount_pct ?? 100);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [archive, setArchive] = useState(false);
  const [choosing, setChoosing] = useState(!bottle);
  const selected = choices.find(c => c.id === ingredient);
  const filtered = choices.filter(c => c.path.toLowerCase().includes(query.trim().toLowerCase()));
  const roots = Array.from(new Set(filtered.map(c => c.root)));

  useEffect(() => {
    const node = dialog.current!;
    node.showModal();
    return () => node.close();
  }, []);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (busy || !ingredient) return;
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
        volume_ml: Number(fields.get('volume')), current_amount_pct: percentage,
        low_stock_threshold: Number(fields.get('threshold')), notes: String(fields.get('notes')).trim() || null,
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
      onCancel={e => { e.preventDefault(); if (!busy) onClose(); }}>
      <header>
        <h2 id="editor-title">{choosing ? 'Choose an ingredient' : refill ? 'Restock' : bottle ? 'Edit item' : 'Add item'}</h2>
        <button type="button" className="bar-link" disabled={busy} onClick={onClose}>Close</button>
      </header>
      {choosing && <div>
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
              setIngredient(item.id);
              setChoosing(false);
              dialog.current?.scrollTo(0, 0);
            }}>
              <strong>{item.name}</strong><small>{item.path}</small>
            </button>)}
        </details>)}
      </div>}
      <form onSubmit={submit} hidden={choosing}>
        <fieldset disabled={busy}>
          <button className="ingredient-choice" type="button" onClick={() => setChoosing(true)}>
            <strong>{selected?.path ?? bottle?.ingredient_name}</strong><small>Change ingredient ›</small>
          </button>
          <label>Item name<input required value={name} onChange={e => setName(e.target.value)} /></label>
          <label>Brand<input name="brand" defaultValue={bottle?.brand ?? ''} /></label>
          <div className="editor-pair">
            <label hidden={selected?.group === 'Garnishes'}>Size (ml)<input name="volume" type="number" required min={1} defaultValue={bottle?.volume_ml ?? 750} /></label>
            <label>Low alert (%)<input name="threshold" type="number" required min={0} max={100} defaultValue={bottle?.low_stock_threshold ?? 20} /></label>
          </div>
          <label>Remaining · {percentage}%
            <input type="range" min="0" max="100" aria-label="Remaining stock" value={percentage}
              onChange={e => setPercentage(Number(e.target.value))} />
          </label>
          <div className="stock-preset">
            {[0, 25, 50, 75, 100].map(n => <button key={n} type="button" aria-pressed={percentage === n}
              onClick={() => setPercentage(n)}>{n === 0 ? 'Empty' : n === 100 ? 'Full' : n + '%'}</button>)}
          </div>
          <label>Notes<textarea name="notes" rows={2} defaultValue={bottle?.notes ?? ''} placeholder="Tasting notes or date opened" /></label>
          {error && <p role="alert">{error}</p>}
          {archive ? <>
            <p>Remove {bottle?.name} from active stock? Recipes will stay in your collection.</p>
            <button className="bar-btn primary" type="submit">Confirm removal</button>
            <button type="button" className="bar-link" onClick={() => setArchive(false)}>Keep item</button>
          </> : <>
            <button className="bar-btn primary" type="submit">{busy ? 'Saving…' : bottle ? 'Save changes' : 'Add to My Bar'}</button>
            {bottle && <button className="bar-link" type="button" onClick={() => setArchive(true)}>Remove from My Bar</button>}
          </>}
        </fieldset>
      </form>
    </dialog>
  );
}
