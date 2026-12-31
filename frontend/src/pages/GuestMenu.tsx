import { useEffect, useRef, useState } from 'react';
import type { PartyMenuRecipe, Order } from '../types';
import Glass from '../components/Glass';
import { nextField } from '../lib/nextField';
import Icon from '../components/Icon';
import api from '../lib/api';
import { usePolling } from '../hooks/usePolling';
import '../guest.css';

type Party = {
  active: boolean; session_id: number | null; name: string | null;
  last_call: boolean; venmo_username: string | null; recipes: PartyMenuRecipe[];
};
const stages = ['pending', 'making', 'ready', 'delivered'];
const messages = {
  pending: 'Order received', making: 'Being made', ready: 'Ready for pickup',
  delivered: 'Enjoy your drink!', cancelled: 'Order cancelled',
};
function savedTicket(key: string) {
  try {
    const value = Number(sessionStorage.getItem(key));
    if (Number.isSafeInteger(value) && value > 0) return value;
  } catch { /* Storage is optional. */ }
  return 0;
}

export default function GuestMenu() {
  const { data, error, refetch } = usePolling<Party>('/api/party/menu', 6000);
  const [seenOpen, setSeenOpen] = useState(false);
  if (data?.active && !seenOpen) setSeenOpen(true);
  return <main className="guest-menu"><div className="guest-wrap">
    <header><Icon name="glass" /> Home Bar</header>
    {error && <p className="guest-alert" role="alert">Can’t reach the bar. <button onClick={refetch}>Retry</button></p>}
    {!data ? !error && <p role="status">Checking the menu…</p> : !data.active ?
      <section role="status"><h1>The bar is closed</h1><p>{seenOpen ? 'Thanks for joining us! Any unfinished tickets have been cancelled.' : 'Ordering will be available when your host opens the bar.'}</p></section>
      : <Menu key={data.session_id} party={data} offline={!!error} refresh={refetch} />}
  </div></main>;
}

function Menu({ party, offline, refresh }: { party: Party; offline: boolean; refresh: () => void }) {
  const key = 'homebar.ticket.' + party.session_id;
  const [receipt, setReceipt] = useState(() => savedTicket(key));
  const [selected, select] = useState(0);
  const [query, search] = useState('');
  const [mocktails, filter] = useState(false);
  const [name, setName] = useState('');
  const [notes, setNotes] = useState('');
  const [sending, setSending] = useState(false);
  const [issue, setIssue] = useState('');
  const top = useRef<HTMLHeadingElement>(null);
  const previous = useRef(0);
  const drink = party.recipes.find(r => r.id === selected);
  const matches = party.recipes.filter(r => (!mocktails || r.category === 'mocktail') &&
    [r.name, r.category, r.glass_type].join(' ').toLowerCase().includes(query.trim().toLowerCase()));
  const progress = usePolling<Pick<Order, 'id' | 'recipe_name' | 'session_id' | 'status'>>(
    '/api/orders/' + receipt + '/progress', 5000, !!receipt);
  const ticket = progress.data?.session_id === party.session_id && progress.data?.id === receipt ? progress.data : null;
  const finished = ticket?.status === 'delivered' || ticket?.status === 'cancelled';
  useEffect(() => {
    if (receipt || selected) {
      top.current?.focus();
      window.scrollTo(0, 0);
    } else document.getElementById('drink-' + previous.current)?.focus();
  }, [receipt, selected]);

  function remember(id: number) {
    try { sessionStorage.setItem(key, String(id)); } catch { /* Still works until reload. */ }
    setReceipt(id);
  }

  async function send() {
    if (sending || offline || !drink || !name.trim()) return;
    setSending(true);
    setIssue('');
    try {
      const order = await api.post<Order>('/api/orders', {
        session_id: party.session_id, recipe_id: drink.id, guest_name: name.trim(), notes: notes.trim() || null,
      });
      remember(order.id);
      select(0);
      setNotes('');
    } catch {
      setIssue('We couldn’t confirm your order. Check with your host before trying again.');
      refresh();
    } finally { setSending(false); }
  }

  return <>
    <div className="guest-banner">
      <small>{party.name || 'Tonight’s menu'}</small>
      <h1 tabIndex={-1} ref={top}>{receipt ? 'Your order' : selected ? 'Your drink' : 'Choose a drink'}</h1>
    </div>
    {party.last_call && <p role="status" className="guest-alert bar-winding-down"><strong>Last call</strong> · The bar is closing soon. {receipt && !finished ? 'Check your ticket for pickup.' : 'Place your final order now.'}</p>}
    {issue && <p role="alert" className="guest-alert">{issue}</p>}
    {receipt ? <section aria-live="polite">
      {progress.loading && <p>Checking your order…</p>}
      {(progress.error || (progress.data && !ticket)) && <p role="alert">Unable to update your drink.
        <button onClick={progress.refetch}>Retry</button></p>}
      {ticket && <>
        <small>Ticket #{receipt}</small>
        <h2>{ticket.recipe_name}</h2>
        {ticket.status !== 'cancelled' && <ol>
          {['Sent', 'Making', 'Ready', 'Served'].map((label, i) => <li key={label}
            aria-current={stages[i] === ticket.status ? 'step' : undefined}
            className={i <= stages.indexOf(ticket.status) ? 'reached' : ''}>{label}</li>)}
        </ol>}
        <strong>{messages[ticket.status]}</strong>
        {!finished && <p>{ticket.status === 'ready' ? 'Come pick it up at the bar.' : 'We’ll update this page when your drink is ready.'}</p>}
        {finished && <button className="guest-cta" onClick={() => remember(0)}>Back to menu →</button>}
      </>}
    </section> : selected ? <form onKeyDown={nextField} onSubmit={event => { event.preventDefault(); void send(); }}>
      <button type="button" disabled={sending} onClick={() => { select(0); setIssue(''); }}>← All drinks</button>
      {drink ? <>
        <div className="guest-selection"><Glass drink={drink} className="guest-photo" featured /><h2>{drink.name}</h2></div>
        <label>Your name<input enterKeyHint="next" required disabled={sending} autoComplete="given-name" maxLength={80}
          value={name} onChange={e => setName(e.target.value)} /></label>
        <label>Requests (optional)<textarea rows={2} disabled={sending} placeholder="Less sweet, extra ice…"
          maxLength={300} value={notes} onChange={e => setNotes(e.target.value)} /></label>
        <button className="guest-cta" disabled={offline || !name.trim() || sending}>{sending ? 'Sending…' : 'Place order'}</button>
      </> : <p role="alert">This drink is no longer available. Please choose another.</p>}
    </form> : <>
      {party.recipes.length > 0 && <div className="guest-filter">
        <input type="search" aria-label="Find a drink" placeholder="Find a drink…" value={query} onChange={e => search(e.target.value)} />
        {(mocktails || party.recipes.some(r => r.category === 'mocktail')) &&
          <button aria-pressed={mocktails} onClick={() => filter(!mocktails)}>Mocktails</button>}
      </div>}
      <div className="guest-drinks">
        {matches.map(r => <button key={r.id} disabled={offline} id={'drink-' + r.id}
          onClick={() => { previous.current = r.id; select(r.id); setNotes(''); }}>
          <Glass drink={r} className="guest-photo" />
          <span>{r.name}<small>{[r.category, r.glass_type].filter(Boolean).join(' · ')}</small></span>
          <span aria-hidden="true">→</span>
        </button>)}
      </div>
      {!matches.length && <p role="status">{party.recipes.length ?
        <>No matching drinks. <button onClick={() => { search(''); filter(false); }}>Clear filters</button></>
        : 'Your host is preparing the menu.'}</p>}
    </>}
    {party.venmo_username && <a href={'https://venmo.com/' + encodeURIComponent(party.venmo_username)}
      target="_blank" rel="noreferrer">Tip on Venmo ↗</a>}
  </>;
}
