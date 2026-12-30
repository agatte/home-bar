import { useLayoutEffect } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useApi } from '../hooks/useApi';
import { usePolling } from '../hooks/usePolling';
import { useService, type Service } from '../hooks/useService';
import type { Order, Recipe, RecipeAvailability } from '../types';
import { formatAmount, parseSteps } from '../lib/recipe';
import { detectTechnique } from '../lib/technique';
import { ticketKey } from '../lib/prep';
import StepTimer from '../components/StepTimer';
import Glass from '../components/Glass';
import { OrderActions, ServiceStatus, TicketTime, TicketTimers } from '../components/ServiceControls';

const labels = { making: 'Making', pending: 'Waiting', ready: 'Ready' } as const;
const groups = ['ready', 'making', 'pending'] as const;

function Preparation({ order, service }: { order: Order; service: Service }) {
  const path = '/api/recipes/' + order.recipe_id;
  const { data: recipe, error, refetch } = useApi<Recipe>(path);
  const stock = usePolling<RecipeAvailability>(path + '/availability', 15000, order.status !== 'ready');
  const steps = parseSteps(recipe?.instructions ?? '');
  const ingredients = recipe?.ingredients ?? [];
  const garnishes = ingredients.filter(i => i.is_garnish);
  const prefix = ticketKey(order);
  const done = steps.filter((_, i) => service.progress[prefix + i]?.checked).length;
  const ready = order.status === 'ready';
  const making = order.status === 'making';
  return (
    <section className={'prep-sheet ' + order.status}>
      <header className="prep-heading">
        <div>
          <div className="bar-label">#{order.id} · {labels[order.status as keyof typeof labels]} · <TicketTime service={service} order={order} /></div>
          <h1>{order.recipe_name}</h1>
          <p>For <strong>{order.guest_name}</strong>{recipe?.glass_type && ' · ' + recipe.glass_type}</p>
        </div>
        {recipe && <Glass drink={recipe} className="prep-photo" featured />}
      </header>
      {order.notes && <p className="guest-note"><strong>Guest request</strong> {order.notes}</p>}
      {ready ? <div className="handoff">
        <h2>Ready for {order.guest_name}</h2>
        <p>Tap Serve after handing over the drink. Measured pours will be deducted from My Bar.</p>
      </div> : error ? <p role="alert">Recipe unavailable. <button className="bar-link" onClick={refetch}>Retry recipe</button></p>
        : !recipe ? <p role="status">Loading recipe…</p> :
        <div className="prep-grid">
          <div>
            <h2>Ingredients</h2>
            {stock.error && <p role="alert">Couldn’t load availability. Check the shelf before pouring.</p>}
            {!ingredients.length && <p>No ingredients listed.</p>}
            <ul>
              {ingredients.filter(i => !i.is_garnish).map(i => {
                const item = stock.data?.ingredients.find(line => line.line_id === i.id);
                const source = item?.bottles?.map(b => b.name + ' #' + b.id).join(' + ');
                return <li key={i.id} className="pour">
                  <div>{item?.adjusted ? item.substitute_name : i.ingredient_name}
                    {i.is_optional ? <small>Optional</small> : item && !stock.error &&
                      <small className={item.status === 'have' ? '' : 'stock-warning'}>
                        {item.staple ? 'On hand · No deduction' : item.adjusted ? 'For ' + i.ingredient_name + ' · ' + source :
                          item.status === 'substitute' ? 'Check swap · ' + item.substitute_name :
                          item.status !== 'have' ? 'Check stock' : item.required_amount == null ? 'Check quantity · ' + source : source}
                      </small>}
                  </div>
                  <strong>{item?.adjusted ? '≈ ' + item.required_ml?.toFixed(1) + ' ml' : i.amount != null ? [formatAmount(i.amount), i.unit].filter(Boolean).join(' ') : i.original_text || i.unit || '—'}</strong>
                </li>;
              })}
            </ul>
            {garnishes.length > 0 && <p className="garnish">Garnish · {garnishes.map(g => g.ingredient_name).join(', ')}</p>}
          </div>
          <div>
            <h2>Preparation {making && <small>{done} / {steps.length}</small>}</h2>
            {!steps.length && <p>No preparation notes.</p>}
            <ol>
              {steps.map((step, index) => {
                const key = prefix + index;
                const checked = !!service.progress[key]?.checked;
                const timer = detectTechnique(step);
                return <li className="prep-step" key={key}>
                  <button className="step-toggle" disabled={!making} aria-pressed={checked}
                    onClick={() => service.stepAction(key, 'toggle')}>
                    <span>{checked ? '✓' : index + 1}</span>{step}
                  </button>
                  {timer && making && <StepTimer service={service} stepKey={key} technique={timer} />}
                </li>;
              })}
            </ol>
          </div>
        </div>}
      <OrderActions service={service} order={order} key={order.status} />
    </section>
  );
}

export default function Bartender() {
  const service = useService();
  const [params, setParams] = useSearchParams();
  const { orders } = service;
  const selected = Number(params.get('ticket'));
  const current = orders.find(o => o.id === selected) ?? orders.find(o => o.status === 'making')
    ?? orders.find(o => o.status === 'ready') ?? orders[0];
  const id = current?.id;
  useLayoutEffect(() => {
    if (id && selected !== id) setParams({ ticket: String(id) }, { replace: true });
    window.scrollTo(0, 0);
  }, [id, selected, setParams]);

  return <div className="host min-h-screen counter-page">
    <div className="bar-wrap">
      <header className="counter-nav">
        <Link to="/orders" className="bar-link">← Queue · {orders.length}</Link>
        {current && <label>Ticket
          <select aria-label="Choose ticket" value={current.id}
            onChange={e => setParams({ ticket: e.target.value }, { replace: true })}>
            {groups.map(group => <optgroup key={group} label={labels[group]}>
              {orders.filter(o => o.status === group).map(o =>
                <option key={o.id} value={o.id}>#{o.id} · {o.guest_name} · {o.recipe_name}</option>)}
            </optgroup>)}
          </select>
        </label>}
        <Link className="bar-link" to="/suggestions">Home Bar</Link>
      </header>
      <ServiceStatus service={service} />
      {current && <>
        <div className="counter-counts">
          {(['pending', 'making', 'ready'] as const).map(group => {
            const tickets = orders.filter(o => o.status === group);
            return <button key={group} disabled={!tickets.length}
              onClick={() => setParams({ ticket: String(tickets[0].id) }, { replace: true })}>
              <strong>{tickets.length}</strong> {labels[group]}
            </button>;
          })}
        </div>
        <div className="counter-body">
          <Preparation key={current.id} service={service} order={current} />
          <aside className="ticket-rail">
            <h2>Order queue</h2>
            {groups.map(group => orders.filter(o => o.status === group).map(o =>
              <button key={o.id} className={'rail-item ' + group} aria-current={o.id === current.id ? 'true' : undefined}
                onClick={() => setParams({ ticket: String(o.id) }, { replace: true })}>
                <span className="ticket-line"><span>#{o.id} · {o.guest_name}</span><small>{labels[group]}</small></span>
                <strong>{o.recipe_name}</strong>
                <TicketTimers order={o} service={service} />
              </button>))}
          </aside>
        </div>
      </>}
    </div>
  </div>;
}
