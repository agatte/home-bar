import { NavLink, Outlet } from 'react-router-dom';
import { usePartyMode } from '../hooks/usePartyMode';

const baseNavItems = [
  { to: '/suggestions', label: 'Discover' },
  { to: '/inventory', label: 'My Bar' },
  { to: '/recipes', label: 'Recipes' },
  { to: '/settings', label: 'Settings' },
];

export default function Layout() {
  const { active, session } = usePartyMode();
  const pendingCount = session?.order_counts?.pending || 0;
  const makingCount = session?.order_counts?.making || 0;
  const activeOrders = pendingCount + makingCount;

  const navItems = active
    ? [
        ...baseNavItems.slice(0, 3),
        { to: '/orders', label: 'Orders' },
        { to: '/bartender', label: 'Bartender' },
        baseNavItems[3],
      ]
    : baseNavItems;

  return (
    <div className="min-h-screen flex flex-col noise-bg">
      {/* Ambient glow */}
      <div className="fixed top-0 left-1/2 -translate-x-1/2 w-[600px] h-[300px] pointer-events-none z-0"
        style={{ background: 'radial-gradient(ellipse, rgba(212,175,55,0.04) 0%, transparent 70%)' }} />

      {/* Nav bar */}
      <header className="sticky top-0 z-50 border-b border-[var(--border-subtle)]"
        style={{ background: 'rgba(10, 10, 10, 0.8)', backdropFilter: 'blur(24px)', WebkitBackdropFilter: 'blur(24px)' }}>
        <div className="max-w-6xl mx-auto px-4 sm:px-6 flex items-center justify-between h-14 sm:h-16">
          <NavLink to="/" className="flex items-center gap-3 group cursor-pointer">
            <div className="w-8 h-8 rounded-full border border-[var(--gold-border)] flex items-center justify-center"
              style={{ background: 'var(--gold-dim)' }}>
              <span className="text-[var(--gold)] text-xs font-bold" style={{ fontFamily: "'Playfair Display', serif" }}>HB</span>
            </div>
            <span className="hidden sm:inline text-lg font-medium tracking-tight text-gold-gradient whitespace-nowrap"
              style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
              Home Bar
            </span>
            {/* Party mode indicator */}
            {active && (
              <span className="flex items-center gap-1.5 ml-2 px-2.5 py-0.5 rounded-full text-xs font-medium"
                style={{ background: 'var(--gold-dim)', border: '1px solid var(--gold-border)', color: 'var(--gold)' }}>
                <span className="w-1.5 h-1.5 rounded-full bg-[var(--gold)] animate-pulse" />
                Live
              </span>
            )}
          </NavLink>
          <nav className="flex gap-1">
            {navItems.map(({ to, label }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `relative px-2.5 sm:px-4 py-2 rounded-full text-[12px] sm:text-[13px] font-medium tracking-wide transition-all duration-300 cursor-pointer ${
                    isActive
                      ? 'text-[var(--gold)] bg-[var(--gold-dim)] border border-[var(--gold-border)]'
                      : 'text-[var(--text-muted)] hover:text-[var(--text-secondary)] border border-transparent'
                  }`
                }
              >
                {label}
                {/* Order count badge */}
                {to === '/orders' && activeOrders > 0 && (
                  <span className="absolute -top-1 -right-1 w-5 h-5 flex items-center justify-center rounded-full text-[10px] font-bold text-black"
                    style={{ background: 'var(--gold)' }}>
                    {activeOrders}
                  </span>
                )}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      {/* Main content */}
      <main className="flex-1 max-w-6xl w-full mx-auto px-6 py-10 relative z-10">
        <Outlet />
      </main>

      {/* Footer accent line */}
      <div className="h-px w-full" style={{ background: 'linear-gradient(90deg, transparent, var(--gold-border), transparent)' }} />
    </div>
  );
}
