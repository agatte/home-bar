import { useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import type { Bottle, Ingredient } from '../types';
import { useApi } from '../hooks/useApi';
import { usePolling } from '../hooks/usePolling';
import BottleEditor from '../components/BottleEditor';
import Icon from '../components/Icon';
import '../inventory.css';

const groups = ['All', 'Bottles', 'Pantry', 'Fresh', 'Garnishes', 'Low stock'] as const;

function flatten(nodes: Ingredient[], parents: string[] = []): Choice[] {
  return nodes.flatMap(node => {
    const fresh = node.suggested_unit === 'count' && node.name.toLowerCase() !== 'sugar cube' &&
      (!parents.length || parents[0] === 'Condiments');
    const path = fresh ? ['Fresh', node.name] : [...parents, node.name];
    const root = path[0];
    const group = ['Spirits', 'Liqueurs', 'Wines & Fortified'].includes(root) ||
      ['spirit', 'liqueur', 'wine'].includes(node.category) ? 'Bottles'
      : root === 'Garnishes' || node.category === 'garnish' ? 'Garnishes'
      : fresh || root === 'Juices' || node.category === 'juice' || /\bfresh\b|\bcream\b|\begg\b/i.test(node.name) ? 'Fresh' : 'Pantry';
    const choice = { unit: node.suggested_unit, id: node.id, name: node.name, path: path.join(' › '), group, root };
    return [...(parents.length || !node.children?.length ? [choice] : []), ...flatten(node.children ?? [], path)];
  });
}

type Choice = { unit?: Bottle['stock_unit']; id: number; name: string; path: string; root: string; group: string };
const isLow = (b: Bottle) => !b.staple && (b.quantity != null ? b.quantity === 0 : b.current_amount_pct <= b.low_stock_threshold);
type Editor = { bottle?: Bottle; refill?: boolean };

export default function Inventory() {
  const stock = usePolling<{ bottles: Bottle[] }>('/api/bottles/', 15000);
  const tree = useApi<{ tree: Ingredient[] }>('/api/ingredients/tree');
  const [params] = useSearchParams();
  const [search, setSearch] = useState(params.get('find') ?? '');
  const [group, setGroup] = useState<string>('All');
  const [editor, setEditor] = useState<Editor | null>(null);
  const [notice, setNotice] = useState('');
  const choices = useMemo(() => flatten(tree.data?.tree ?? []), [tree.data]);
  const byId = new Map(choices.map(item => [item.id, item]));
  const bottles = stock.data?.bottles ?? [];
  const low = bottles.filter(isLow).sort((a, b) => a.current_amount_pct - b.current_amount_pct);
  const term = search.trim().toLowerCase();
  const rows = bottles.filter(b => {
    const item = byId.get(b.ingredient_id);
    return (group === 'All' || (group === 'Low stock' ? isLow(b) :
      group === 'Pantry' ? item?.group !== 'Bottles' : item?.group === group)) &&
      [b.name, b.brand, b.ingredient_name, item?.path, '#' + b.id].some(s => s?.toLowerCase().includes(term));
  });
  const bottled = bottles.filter(b => byId.get(b.ingredient_id)?.group === 'Bottles').length;
  const clear = () => { setGroup('All'); setSearch(''); };
  const open = (selection: Editor) => { setNotice(''); setEditor(selection); };
  const unavailable = !tree.data || !!stock.error || stock.loading;
  return (
    <div className="inventory">
      <section className="shelf-banner">
        <div>
          <span className="bar-label">Your collection</span>
          <h1>My Bar</h1>
          <p>{unavailable ? 'Checking stock…' : bottled + (bottled === 1 ? ' bottle · ' : ' bottles · ') + (bottles.length - bottled) + (bottles.length - bottled === 1 ? ' pantry item' : ' pantry items')}</p>
        </div>
        <button className="bar-btn primary" disabled={unavailable} onClick={() => open({})}>+ Add item</button>
      </section>
      {tree.error && <p role="alert">Ingredient list unavailable. <button className="bar-link" onClick={tree.refetch}>Retry</button></p>}
      {stock.error && <p role="alert">Stock unavailable. Saved amounts may be out of date. <button className="bar-link" onClick={stock.refetch}>Retry</button></p>}
      {notice && <p role="status" className="in-stock-message">{notice}</p>}
      <div className="bar-split">
        <aside className="bar-service restock">
          <div className="flex items-center justify-between gap-2">
            <h2>Restock</h2>
            {!unavailable && low.length > 0 ? <button className="bar-link" onClick={() => { setSearch(''); setGroup('Low stock'); }}>
              {low.length} low ›
            </button> : <span className="text-sm">{unavailable ? 'Unavailable' : 'No alerts'}</span>}
          </div>
          {!unavailable && (low.length ? low.slice(0, 4).map(b =>
            <button className="bar-job" key={b.id} onClick={() => open({ bottle: b, refill: true })}>
              <span className="flex-1"><strong>{b.name}</strong><small>#{b.id} · {b.ingredient_name}</small></span>
              <span>{b.quantity === 0 ? 'Empty' : b.current_amount_pct + '%'}</span><span>Refill ›</span>
            </button>) : <p>{bottles.length ? 'Everything is above its alert level.' : 'Your low-stock alerts will appear here.'}</p>)}
          <Link className="bar-btn" to="/suggestions">Discover drinks →</Link>
        </aside>
        <section className="min-w-0">
          <h2>On the shelf</h2>
          <label className="bar-search"><Icon name="search" />
            <input type="search" placeholder="Bottle, brand or ingredient" aria-label="Search my bar"
              value={search} onChange={e => setSearch(e.target.value)} />
          </label>
          <div className="bar-filters">
            {groups.map(g => <button key={g} aria-pressed={group === g} onClick={() => setGroup(g)}>{g}</button>)}
          </div>
          {group === 'Fresh' && <p className="stock-tip">Check freshness before use. This list groups juices and other fresh ingredients by name or category.</p>}
          {group === 'Garnishes' && <p className="stock-tip">Garnishes are tracked separately from required pours.</p>}
          {!unavailable && !rows.length && <div className="empty-shelf">
            <h3>{bottles.length ? 'No matching items' : 'Start your collection'}</h3>
            {(group !== 'All' || search) && <button className="bar-link" onClick={clear}>Clear filters</button>}
            <button className="bar-link" onClick={() => open({})}>Browse ingredients →</button>
          </div>}
          {rows.map(b => {
            const item = byId.get(b.ingredient_id);
            const pct = b.current_amount_pct;
            const garnish = item?.group === 'Garnishes';
            return <button className="shelf-item" key={b.id} disabled={unavailable} onClick={() => open({ bottle: b })}>
              <span className="bottle-mark" aria-hidden="true"><Icon name="bottle" /></span>
              <span className="min-w-0">
                <span className="bar-name">{b.name}</span>
                <small>{[b.brand, b.ingredient_name, b.stock_unit && b.stock_unit !== 'ml' ? null : garnish ? 'Garnish' : b.volume_ml + ' ml', '#' + b.id].filter(Boolean).join(' · ')}</small>
                {item?.group === 'Fresh' && <small>Fresh</small>}
              </span>
              {b.staple ? <strong className="stock-level">{b.stock_unit === 'on_hand' ? 'On hand' : 'Staple'}</strong> :
                b.quantity != null ? <strong className={'stock-level' + (isLow(b) ? ' low' : '')}>{b.quantity === 0 ? 'Empty' : Number(b.quantity.toFixed(2)) + (b.stock_unit === 'g' ? ' g' : ' left')}</strong> :
                <span className={'stock-level' + (isLow(b) ? ' low' : '')}>
                <strong>{pct === 0 ? 'Empty' : (isLow(b) ? 'Low · ' : '') + pct + '%'}</strong>
                <span className="stock-track"><span style={{ width: pct + '%' }} /></span>
                {!garnish && <small>≈ {Math.round(b.remaining_ml ?? pct * b.volume_ml / 100)} ml</small>}
              </span>}
              <span aria-hidden="true">›</span>
            </button>;
          })}
        </section>
      </div>
      {editor && <BottleEditor choices={choices} bottle={editor.bottle} refill={editor.refill}
        initialFilter={editor.bottle ? '' : search} onClose={() => setEditor(null)}
        onSaved={message => {
          if (!editor.bottle) clear();
          setNotice(message);
          setEditor(null);
          stock.refetch();
        }} />}
    </div>
  );
}
