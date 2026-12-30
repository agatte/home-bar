import { useEffect, useState } from 'react';
import api from '../lib/api';
import type { Order } from '../types';
import type { Technique } from '../lib/technique';
import { reconcile, updateStep, type Progress, type PrepAction } from '../lib/prep';
import { enableTone, playTimerTone } from '../lib/timerTone';
import { usePolling } from './usePolling';

const storageKey = 'home-bar:prep:1';

function restore(): Progress {
  try {
    const saved = JSON.parse(sessionStorage.getItem(storageKey) || '{}');
    return saved && Object.values(saved).every(step => step && typeof step === 'object') ? saved : {};
  } catch { return {}; }
}

export function useService() {
  const queue = usePolling<{ orders: Order[] }>('/api/orders/queue', 2500);
  const [progress, setProgress] = useState<Progress>(restore);
  const [now, setNow] = useState(Date.now);
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState('');
  const [notice, setNotice] = useState('');
  const orders = queue.data?.orders ?? [];

  useEffect(() => {
    try { sessionStorage.setItem(storageKey, JSON.stringify(progress)); }
    catch { /* Storage may be disabled. Keep the current view usable. */ }
  }, [progress]);

  useEffect(() => {
    if (!queue.data) return;
    const tick = () => {
      const time = Date.now();
      setNow(time);
      const result = reconcile(progress, queue.data!.orders, time);
      if (result.completed) playTimerTone();
      setProgress(result.progress);
    };
    const initial = window.setTimeout(tick, 0);
    const running = Object.values(progress).some(step => step.deadline);
    const interval = window.setInterval(tick, running ? 250 : 15000);
    window.addEventListener('focus', tick);
    return () => {
      window.clearTimeout(initial);
      window.clearInterval(interval);
      window.removeEventListener('focus', tick);
    };
  }, [progress, queue.data]);

  function stepAction(key: string, action: PrepAction, technique?: Technique) {
    if (action === 'start') enableTone();
    const time = Date.now();
    setNow(time);
    setProgress(prev => ({ ...prev, [key]: updateStep(prev[key], action, time, technique) }));
  }

  const blocked = busy || queue.refreshing || !!queue.error;
  async function change(order: Order, cancel = false) {
    if (blocked) return;
    const path = '/api/orders/' + order.id;
    setBusy(true);
    setFailure('');
    setNotice('');
    try {
      if (cancel) await api.delete(path);
      else if (order.status === 'ready') await api.post(path + '/complete?deduct_stock=true');
      else await api.patch(path + '/status', { status: order.status === 'pending' ? 'making' : 'ready' });
      const outcome = cancel ? 'cancelled' : order.status === 'ready' ? 'served' :
        order.status === 'making' ? 'ready' : 'started';
      setNotice('Ticket #' + order.id + ' · ' + order.guest_name + ' · ' + outcome);
    } catch {
      setFailure('Could not confirm the update to #' + order.id + '. Check the refreshed queue before retrying.');
    } finally {
      queue.refetch();
      setBusy(false);
    }
  }

  return { orders, now, progress, stepAction, blocked, change, failure, notice, queue };
}

export type Service = ReturnType<typeof useService>;
