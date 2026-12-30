import DrinkImage from '../components/DrinkImage';
import { useState } from 'react';
import type { PartyMenuRecipe, Order } from '../types';
import { usePartyMode } from '../hooks/usePartyMode';
import { useApi } from '../hooks/useApi';
import api from '../lib/api';
import { usePolling } from '../hooks/usePolling';
import CocktailOfTheDay from '../components/CocktailOfTheDay';

type Phase = 'browse' | 'order' | 'status';

export default function GuestMenu() {
  const party = usePartyMode();
  if (party.loading || (party.error && !party.active)) {
    return <main className="min-h-screen grid place-items-center bg-[#faf8f4] text-stone-800">
      {party.error ? <button onClick={party.refetch}>Cannot reach the bar. Retry</button> : 'Checking the menu…'}
    </main>;
  }
  return <Menu key={party.session?.id ?? 'closed'} partyState={party} />;
}

function Menu({ partyState }: { partyState: ReturnType<typeof usePartyMode> }) {
  const [phase, setPhase] = useState<Phase>('browse');
  const [orderError, setOrderError] = useState('');
  const { data, loading, error, refetch } = useApi<{ recipes: PartyMenuRecipe[] }>(
    partyState.active ? '/api/party/menu' : ''
  );
  const recipes = data?.recipes ?? [];
  const [selectedRecipe, setSelectedRecipe] = useState<PartyMenuRecipe | null>(null);
  const [guestName, setGuestName] = useState(() => {
    try { return localStorage.getItem('hb_guest_name') || ''; } catch { return ''; }
  });
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [lastOrderId, setLastOrderId] = useState<number | null>(null);
  // Poll order status when in status phase
  const sessionId = partyState?.session?.id;
  const { data: myOrders, error: statusError } = usePolling<{ orders: Order[] }>(
    lastOrderId ? `/api/orders?guest_name=${encodeURIComponent(guestName.trim())}&session_id=${sessionId}` : '',
    5000,
    phase === 'status',
  );

  const latestOrder = myOrders?.orders?.find(o => o.id === lastOrderId);

  const handleSelect = (recipe: PartyMenuRecipe) => {
    setOrderError('');
    setSelectedRecipe(recipe);
    setPhase('order');
  };

  const handleOrder = async () => {
    if (!selectedRecipe || !guestName.trim()) return;
    setSubmitting(true);
    setOrderError('');
    try {
      const order = await api.post<Order>('/api/orders', {
        session_id: sessionId,
        recipe_id: selectedRecipe.id,
        guest_name: guestName.trim(),
        notes: notes.trim() || null,
      });
      try { localStorage.setItem('hb_guest_name', guestName.trim()); } catch { /* optional */ }
      setLastOrderId(order.id);
      setNotes('');
      setPhase('status');
    } catch (err) {
      setOrderError(err instanceof Error ? err.message : 'Unable to place order');
      partyState.refetch();
    }
    setSubmitting(false);
  };

  const handleOrderAnother = () => {
    setSelectedRecipe(null);
    setPhase('browse');
  };

  const partyName = partyState?.session?.name || 'Tonight\'s Menu';
  const venmoUsername = partyState?.venmo_username;
  const isActive = partyState?.active;
  const lastCall = partyState.last_call;

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: '#faf8f4', color: '#1a1a1a' }}>
        <p style={{ color: '#6b6560' }}>Loading menu...</p>
      </div>
    );
  }

  if (!isActive) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: '#faf8f4', color: '#1a1a1a' }}>
        <div className="text-center px-6">
          <h1 className="text-3xl font-medium mb-3" style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
            The bar is closed
          </h1>
          <p style={{ color: '#6b6560' }}>Check back when the host starts a party!</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen" style={{ background: '#faf8f4', color: '#1a1a1a' }}>
      {/* Header */}
      <header className="sticky top-0 z-50 px-5 py-5 border-b" style={{ background: 'rgba(250, 248, 244, 0.9)', backdropFilter: 'blur(16px)', borderColor: '#e8e4de' }}>
        <h1 className="text-2xl font-medium text-center" style={{ fontFamily: "'Playfair Display', Georgia, serif", color: '#1a1a1a' }}>
          {partyName}
        </h1>
      </header>

      <div className="max-w-lg mx-auto px-5 py-6">

        {(partyState.error || statusError) && <p role="alert">Connection lost. Retrying…</p>}
        {error && <button onClick={refetch}>Menu unavailable. Retry</button>}
        {/* LAST CALL BANNER */}
        {lastCall && (
          <div className="mb-6 p-4 rounded-2xl text-center" style={{ background: '#fef3cd', border: '1px solid #f0d060', color: '#856404' }}>
            <p className="text-lg font-medium" style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>
              Last Call
            </p>
            <p className="text-sm mt-1">The bar is winding down — get your last order in!</p>
          </div>
        )}

        {/* BROWSE PHASE */}
        {phase === 'browse' && (
          <>
            {/* Featured cocktail — only selectable if on the party menu */}
            <div className="mb-6">
              <CocktailOfTheDay
                menu={recipes}
                variant="light"
                linkable={false}
                onSelect={(recipe) => {
                  const onMenu = recipes.find((r) => r.id === recipe.id);
                  if (onMenu) handleSelect(onMenu);
                }}
              />
            </div>

            <p className="text-center mb-6" style={{ color: '#6b6560', fontSize: '16px' }}>
              {recipes.length ? 'Tap a drink to order' : 'No drinks on the menu yet'}
            </p>
            <div className="space-y-4">
              {recipes.map((recipe) => (
                <button
                  key={recipe.id}
                  onClick={() => handleSelect(recipe)}
                  className="w-full flex items-center gap-5 p-5 rounded-2xl border text-left transition-all duration-200 cursor-pointer active:scale-[0.98]"
                  style={{ background: '#ffffff', borderColor: '#e8e4de' }}
                >
                  <DrinkImage drink={recipe} className="w-20 h-20 rounded-xl object-cover shrink-0" />
                  <div className="min-w-0 flex-1">
                    <h3 className="text-xl font-medium" style={{ fontFamily: "'Playfair Display', Georgia, serif", color: '#1a1a1a' }}>
                      {recipe.name}
                    </h3>
                    <div className="flex flex-wrap items-center gap-2 mt-2">
                      <span className="text-sm px-2.5 py-0.5 rounded-full capitalize" style={{ background: '#f0ece6', color: '#6b6560' }}>
                        {recipe.category}
                      </span>
                      {recipe.glass_type && (
                        <span className="text-sm" style={{ color: '#6b6560' }}>{recipe.glass_type}</span>
                      )}
                    </div>
                  </div>
                  <span style={{ color: '#d4af37', fontSize: '24px' }}>&rarr;</span>
                </button>
              ))}
            </div>
          </>
        )}

        {/* ORDER PHASE */}
        {phase === 'order' && selectedRecipe && (
          <div>
            <button onClick={() => setPhase('browse')} className="text-base mb-6 cursor-pointer" style={{ color: '#6b6560' }}>
              &larr; Back to menu
            </button>

            {/* Selected drink card */}
            <div className="rounded-2xl overflow-hidden mb-8 border" style={{ background: '#fff', borderColor: '#e8e4de' }}>
              {selectedRecipe.image_url && (
                <img src={selectedRecipe.image_url} alt={selectedRecipe.name}
                  className="w-full h-56 object-cover" />
              )}
              <div className="p-6">
                <h2 className="text-3xl font-medium mb-2" style={{ fontFamily: "'Playfair Display', Georgia, serif", color: '#1a1a1a' }}>
                  {selectedRecipe.name}
                </h2>
                <span className="text-sm px-3 py-1 rounded-full capitalize" style={{ background: '#f0ece6', color: '#6b6560' }}>
                  {selectedRecipe.category}
                </span>
              </div>
            </div>

            {/* Order form */}
            <div className="space-y-5">
              <div>
                <label className="block text-base font-medium mb-2" style={{ color: '#3a3530' }}>Your name</label>
                <input
                  type="text"
                  aria-label="Your name" maxLength={80} value={guestName}
                  onChange={(e) => setGuestName(e.target.value)}
                  placeholder="Enter your name"
                  className="w-full px-5 py-4 rounded-xl border text-lg focus:outline-none"
                  style={{ background: '#fff', borderColor: '#e8e4de', color: '#1a1a1a', fontSize: '18px' }}
                  autoFocus={!guestName}
                />
              </div>
              <div>
                <label className="block text-base font-medium mb-2" style={{ color: '#3a3530' }}>Special requests <span style={{ color: '#6b6560' }}>(optional)</span></label>
                <input
                  type="text"
                  aria-label="Special requests" value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Less sweet, no ice, etc."
                  className="w-full px-5 py-4 rounded-xl border text-lg focus:outline-none"
                  style={{ background: '#fff', borderColor: '#e8e4de', color: '#1a1a1a', fontSize: '18px' }}
                />
              </div>
              {orderError && <p role="alert" className="text-red-800">{orderError}</p>}
              <button
                onClick={handleOrder}
                disabled={submitting || !!partyState.error || !guestName.trim()}
                className="w-full py-4 rounded-xl text-black font-semibold text-lg disabled:opacity-50 cursor-pointer transition-all active:scale-[0.98]"
                style={{ background: '#d4af37' }}
              >
                {submitting ? 'Ordering...' : 'Place Order'}
              </button>
            </div>
          </div>
        )}

        {/* STATUS PHASE */}
        {phase === 'status' && (
          <div className="text-center py-12">
            {latestOrder ? (
              <>
                <div className="mb-10">
                  {latestOrder.status === 'pending' && (
                    <>
                      <div className="text-6xl mb-6">🎫</div>
                      <h2 className="text-3xl font-medium mb-3" style={{ fontFamily: "'Playfair Display', Georgia, serif", color: '#1a1a1a' }}>In the Queue</h2>
                      <p className="text-lg" style={{ color: '#6b6560' }}>Your <strong>{latestOrder.recipe_name}</strong> is waiting to be made</p>
                    </>
                  )}
                  {latestOrder.status === 'making' && (
                    <>
                      <div className="text-6xl mb-6 animate-pulse">🍸</div>
                      <h2 className="text-3xl font-medium mb-3" style={{ fontFamily: "'Playfair Display', Georgia, serif", color: '#1a1a1a' }}>Being Made</h2>
                      <p className="text-lg" style={{ color: '#6b6560' }}>Your <strong>{latestOrder.recipe_name}</strong> is being crafted</p>
                    </>
                  )}
                  {latestOrder.status === 'ready' && (
                    <>
                      <div className="text-6xl mb-6">✨</div>
                      <h2 className="text-3xl font-medium mb-3" style={{ fontFamily: "'Playfair Display', Georgia, serif", color: '#16a34a' }}>Ready!</h2>
                      <p className="text-lg" style={{ color: '#6b6560' }}>Your <strong>{latestOrder.recipe_name}</strong> is ready — come grab it!</p>
                    </>
                  )}
                  {latestOrder.status === 'delivered' && (
                    <>
                      <div className="text-6xl mb-6">🥂</div>
                      <h2 className="text-3xl font-medium mb-3" style={{ fontFamily: "'Playfair Display', Georgia, serif", color: '#1a1a1a' }}>Cheers!</h2>
                      <p className="text-lg" style={{ color: '#6b6560' }}>Enjoy your <strong>{latestOrder.recipe_name}</strong></p>
                    </>
                  )}
                  {latestOrder.status === 'cancelled' && (
                    <>
                      <div className="text-6xl mb-6">😕</div>
                      <h2 className="text-3xl font-medium mb-3" style={{ fontFamily: "'Playfair Display', Georgia, serif", color: '#1a1a1a' }}>Cancelled</h2>
                      <p className="text-lg" style={{ color: '#6b6560' }}>Your order was cancelled</p>
                    </>
                  )}
                </div>

                <button
                  onClick={handleOrderAnother}
                  className="px-8 py-4 rounded-xl font-medium text-lg cursor-pointer transition-all"
                  style={{ background: '#f0ece6', color: '#3a3530' }}
                >
                  Order Another Drink
                </button>
              </>
            ) : (
              <p className="text-lg" style={{ color: '#6b6560' }}>Loading order status...</p>
            )}
          </div>
        )}

        {/* TIP JAR */}
        {venmoUsername && (
          <div className="mt-10 pt-8 border-t text-center" style={{ borderColor: '#e8e4de' }}>
            <p className="text-sm mb-3" style={{ color: '#6b6560' }}>Enjoying the drinks?</p>
            <a
              href={`https://venmo.com/${venmoUsername}`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-block px-6 py-3 rounded-xl font-medium text-sm cursor-pointer transition-all"
              style={{ background: '#008CFF', color: '#fff' }}
            >
              Tip on Venmo
            </a>
            <p className="text-xs mt-2" style={{ color: '#c0b8b0' }}>@{venmoUsername}</p>
          </div>
        )}
      </div>
    </div>
  );
}
