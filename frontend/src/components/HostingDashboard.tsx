import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import type { PartySession, PartyMenuRecipe } from '../types';
import { useApi } from '../hooks/useApi';
import { usePolling } from '../hooks/usePolling';
import type { usePartyMode } from '../hooks/usePartyMode';
import { guestWifiUrl, hostingUrl } from '../lib/hosting';
import PartyClosing from './PartyClosing';
import '../hosting.css';

type Room = { session_id: number; mode?: string; lights_on?: number; state?: string;
  track?: string; artist?: string; volume?: number; muted?: boolean };

export default function HostingDashboard({ party, session }: {
  party: ReturnType<typeof usePartyMode>; session: PartySession;
}) {
  const health = useApi<{ home_hub_available: boolean }>('/health');
  const enabled = !!health.data?.home_hub_available;
  const room = usePolling<Room>('/api/party/room', 12000, enabled && !party.error);
  const live = !room.error && !party.error && room.data?.session_id === session.id ? room.data : null;
  const menu = useApi<{ session_id: number; recipes: PartyMenuRecipe[] }>('/api/party/menu');
  const items = menu.data?.session_id === session.id ? menu.data.recipes : null;
  const counts = session.order_counts;
  const open = counts.pending + counts.making + counts.ready;
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 15000);
    return () => window.clearInterval(timer);
  }, []);
  const elapsed = Math.max(0, Math.floor((now - Date.parse(session.started_at)) / 60000));
  const hub = hostingUrl();
  const playing = live?.state === 'PLAYING';
  const silent = live?.muted || live?.volume === 0;

  return <div className="hosting-board">
    <header className="hosting-hero">
      <div className="bar-label">{party.error ? 'Reconnecting' : party.last_call ? 'Last call' : 'Bar open'} · {elapsed >= 60 && Math.floor(elapsed / 60) + 'h '}{elapsed % 60} min</div>
      <h1>{session.name}</h1>
      <div className="hosting-actions">
        <Link className="bar-btn primary" to="/bartender">Bartender</Link>
        <Link className="bar-btn" to="/orders">Orders · {open}</Link>
        {enabled && !party.error && <a className="bar-btn invite-guests" href={guestWifiUrl()} target="_blank" rel="noopener" referrerPolicy="strict-origin">Invite guests ↗</a>}
      </div>
    </header>
    {party.error && <p role="alert">Party status unavailable. Counts may be out of date. <button onClick={party.refetch}>Retry</button></p>}
    {party.last_call && <p role="status" className="hosting-call">Last call is live. Guests can still order until the bar closes. Finish open tickets before closing.</p>}
    <div className="hosting-counts">
      {[[session.ordering_guests ?? '—', 'Guests ordering'], [counts.pending, 'Waiting'], [counts.making, 'Making'],
        [counts.ready, 'Ready'], [counts.delivered, 'Served']].map(([n,label]) =>
        <div key={label}><strong>{n}</strong>{label}</div>)}
    </div>
    <div className="hosting-columns">
      <section className="hosting-panel">
        <div className="bar-label">Guest view</div>
        <h2>Tonight’s menu {items && <span>· {items.length}</span>}</h2>
        {items ? <>
          {items.slice(0, 5).map(item => <div className="hosting-drink" key={item.id}>
            <strong>{item.name}</strong><small>{item.category}</small>
          </div>)}
          {!items.length && <p>No drinks on this menu.</p>}
          <Link to="/menu" target="_blank" rel="noreferrer" className="bar-link">Preview full menu ↗</Link>
        </> : menu.loading ? <p>Loading drinks…</p> : <button className="bar-link" onClick={menu.refetch}>Menu unavailable · Retry</button>}
      </section>
      <section className="hosting-panel">
        <div className="bar-label">HomeHub</div><h2>In the room</h2>
        {enabled ? <>
          {live?.mode ? <div className="hosting-drink"><strong>{live.mode === 'social' ? 'Social active' : 'Mode · ' + live.mode.replaceAll('_', ' ')}</strong>
            <small>{live.lights_on == null ? 'Lights unavailable' : live.lights_on + ' lights on'}</small></div>
            : <p>{room.loading ? 'Checking the room…' : 'Room status unavailable. You can still take orders.'}</p>}
          <div className="hosting-music">
            <div className="bar-label">{playing ? 'Now playing' : live?.state === 'PAUSED_PLAYBACK' ? 'Paused' : live?.state === 'STOPPED' ? 'Stopped' : 'Sonos'}</div>
            <strong>{live?.track || (playing ? 'Playing' : live?.volume == null ? 'Status unavailable' : 'No track selected')}</strong>
            {live?.artist && <p>{live.artist}</p>}
            <p>{live?.muted ? 'Muted' : live?.volume != null ? 'Volume · ' + live.volume : ''}{playing && silent && ' · Playing silently'}</p>
          </div>
          <a href={hub.href} className="bar-link" target="_blank" rel="noreferrer">Social &amp; music controls ↗</a>
        </> : <p>{health.loading ? 'Checking HomeHub…' : 'HomeHub unavailable. The bar works independently.'}</p>}
      </section>
    </div>
    <section className="hosting-panel">
      <div className="hosting-actions"><h2>Wind down</h2><Link className="bar-link" to="/settings">Party settings →</Link></div>
      <p>Last call warns guests and closes orders after 15 minutes. End Party closes immediately. End guest access and Social separately in HomeHub.</p>
      <PartyClosing party={party} />
    </section>
  </div>;
}
