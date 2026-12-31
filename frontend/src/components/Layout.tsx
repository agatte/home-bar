import { Link, NavLink, Outlet, useLocation } from 'react-router-dom';
import { usePartyMode } from '../hooks/usePartyMode';
import Icon from './Icon';
import '../host.css';
import '../discovery.css';

export default function Layout() {
  const { pathname } = useLocation();
  const party = usePartyMode();
  const counts = party.session?.order_counts;
  const open = (counts?.pending || 0) + (counts?.making || 0) + (counts?.ready || 0);
  const live = party.active && !party.error;
  const links = [
    ['/suggestions', 'Discover', 'glass'],
    ['/inventory', 'My Bar', 'bottle'],
    ['/recipes', 'Recipes', 'book'],
    ...(live ? [['/bartender', 'Bartender', 'bell'] as const] : []),
    ['/settings', 'Settings', 'settings'],
  ] as const;
  return (
    <div className="host min-h-screen">
      <button className="skip-content" onClick={() => document.getElementById('bar-content')?.focus()}>Skip to content</button>
      <header className="host-head">
        <div className="bar-wrap">
          <Link className="brand" to="/suggestions"><Icon name="glass" />Home Bar</Link>
          <nav aria-label="Main">
            {links.map(([to, label, icon]) => (
              <NavLink key={to} to={to} onClick={event => {
                if (pathname !== to || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
                event.preventDefault();
                window.scrollTo(0, 0);
              }}><Icon name={icon} />{label}</NavLink>
            ))}
          </nav>
          <Link aria-current={pathname === '/plan' ? 'page' : undefined} className="bar-state" to={party.error ? '/settings' : '/plan'}>
            {party.error ? 'Check status' : party.loading ? 'Checking…' : live
              ? (party.last_call ? 'Last call' : 'Bar open') + ' · ' + open : 'Host a party'}
          </Link>
        </div>
      </header>
      <main className="bar-wrap" id="bar-content" tabIndex={-1}><Outlet context={party} /></main>
    </div>
  );
}
