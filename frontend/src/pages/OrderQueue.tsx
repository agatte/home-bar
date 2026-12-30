import { useState } from 'react';
import type { Order } from '../types';
import { usePolling } from '../hooks/usePolling';
import api from '../lib/api';

function timeAgo(isoString: string | null): string {
  if (!isoString) return '';
  const diff = Date.now() - new Date(isoString).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  return `${Math.floor(mins / 60)}h ${mins % 60}m ago`;
}

type Column = { key: string; label: string; orders: Order[]; color: string; actions: (order: Order) => ActionBtn[] };
type ActionBtn = { label: string; onClick: () => Promise<void>; style: string };

export default function OrderQueue() {
  // Single data source — all active orders in one poll
  const { data: allData, refetch, loading, error } = usePolling<{ orders: Order[] }>(
    '/api/orders/queue', 5000
  );

  const [failure, setFailure] = useState('');
  const [busy, setBusy] = useState(false);
  const run = async (action: ActionBtn) => {
    setBusy(true);
    setFailure('');
    try { await action.onClick(); }
    catch { setFailure('Order could not be updated. Check the queue and retry.'); refetch(); }
    finally { setBusy(false); }
  };
  const allOrders = allData?.orders || [];
  const pending = allOrders.filter(o => o.status === 'pending');
  const making = allOrders.filter(o => o.status === 'making');
  const ready = allOrders.filter(o => o.status === 'ready');

  const advance = async (orderId: number, status: string) => {
    await api.patch(`/api/orders/${orderId}/status`, { status });
    refetch();
  };

  const complete = async (orderId: number) => {
    await api.post(`/api/orders/${orderId}/complete?deduct_stock=true`);
    refetch();
  };

  const cancel = async (orderId: number) => {
    await api.delete(`/api/orders/${orderId}`);
    refetch();
  };

  const columns: Column[] = [
    {
      key: 'pending', label: 'Pending', orders: pending,
      color: 'var(--gold)',
      actions: (o) => [
        { label: 'Start Making', onClick: () => advance(o.id, 'making'), style: 'bg-[var(--gold)] text-black' },
        { label: 'Cancel', onClick: () => cancel(o.id), style: 'bg-transparent text-[var(--text-muted)] border border-[var(--border)]' },
      ],
    },
    {
      key: 'making', label: 'Making', orders: making,
      color: '#f59e0b',
      actions: (o) => [
        { label: 'Mark Ready', onClick: () => advance(o.id, 'ready'), style: 'bg-amber-500 text-black' },
        { label: 'Cancel', onClick: () => cancel(o.id), style: 'bg-transparent text-[var(--text-muted)] border border-[var(--border)]' },
      ],
    },
    {
      key: 'ready', label: 'Ready', orders: ready,
      color: '#22c55e',
      actions: (o) => [
        { label: 'Delivered', onClick: () => complete(o.id), style: 'bg-emerald-500 text-black' },
      ],
    },
  ];

  const totalActive = pending.length + making.length + ready.length;

  return (
    <div>
      <div className="flex items-end justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold text-[var(--text-primary)]"
            style={{ fontFamily: "'Playfair Display', Georgia, serif" }}>Orders</h1>
          <p className="text-sm text-[var(--text-muted)] mt-1">
            {totalActive} active order{totalActive !== 1 ? 's' : ''}
          </p>
        </div>
      </div>

      {loading && <p>Loading orders…</p>}
      {(error || failure) && <p role="alert" className="mb-4 text-red-300">{error || failure}</p>}
      {!loading && !error && totalActive === 0 && (
        <div className="text-center py-20">
          <h2 className="text-2xl text-[var(--text-muted)] mb-2" style={{ fontFamily: "'Playfair Display', serif" }}>
            No orders yet
          </h2>
          <p className="text-sm text-[var(--text-muted)]">Orders will appear here when guests order from the menu</p>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {columns.map((col) => (
          <div key={col.key}>
            {/* Column header */}
            <div className="flex items-center gap-2 mb-4">
              <span className="w-2.5 h-2.5 rounded-full" style={{ background: col.color }} />
              <h2 className="text-sm font-semibold text-[var(--text-secondary)] uppercase tracking-wider">
                {col.label}
              </h2>
              {col.orders.length > 0 && (
                <span className="text-xs font-mono px-2 py-0.5 rounded-full"
                  style={{ background: `${col.color}20`, color: col.color }}>
                  {col.orders.length}
                </span>
              )}
            </div>

            {/* Order cards */}
            <div className="space-y-3">
              {col.orders.map((order) => (
                <div key={order.id} className="glass-card p-4">
                  <div className="flex items-start justify-between mb-2">
                    <div>
                      <p className="text-sm font-semibold text-[var(--text-primary)]">{order.guest_name}</p>
                      <p className="text-[var(--gold)] font-medium text-sm mt-0.5"
                        style={{ fontFamily: "'Playfair Display', serif" }}>
                        {order.recipe_name}
                      </p>
                    </div>
                    <span className="text-xs text-[var(--text-muted)]">
                      {timeAgo(col.key === 'making' ? order.started_at : order.created_at)}
                    </span>
                  </div>

                  {order.notes && (
                    <p className="text-xs text-[var(--text-muted)] italic mb-3 px-2 py-1.5 rounded-lg"
                      style={{ background: 'var(--bg-base)' }}>
                      &ldquo;{order.notes}&rdquo;
                    </p>
                  )}

                  <div className="flex gap-2">
                    {col.actions(order).map((action) => (
                      <button
                        key={action.label}
                        disabled={busy || !!error} onClick={() => run(action)}
                        className={`flex-1 py-2 rounded-lg text-xs font-medium cursor-pointer transition-all duration-200 ${action.style}`}
                      >
                        {action.label}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
