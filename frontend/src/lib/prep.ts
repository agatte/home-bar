import type { Order } from '../types';
import type { Technique } from './technique';

export type Step = { checked: boolean; deadline?: number; paused?: number; label?: string };
export type Progress = Record<string, Step>;
export type PrepAction = 'toggle' | 'start' | 'pause' | 'reset';

export function ticketKey(order: Order) {
  return [order.session_id, order.id, order.created_at, order.recipe_id].join('/') + '/';
}

export function updateStep(step: Step | undefined, action: PrepAction, now: number, technique?: Technique): Step {
  if (action === 'toggle') return { checked: !step?.checked };
  if (action === 'pause' && step?.deadline) {
    if (step.deadline <= now) return { checked: true, label: step.label };
    return { checked: false, paused: step.deadline - now, label: step.label };
  }
  if (action === 'start' && technique) {
    return { checked: false, deadline: now + (step?.paused ?? technique.durationSec * 1000), label: technique.label };
  }
  return { checked: false };
}

export function reconcile(progress: Progress, orders: Order[], now: number) {
  const active = new Set(orders.filter(o => o.status === 'making').map(ticketKey));
  let changed = false;
  let completed = false;
  const next: Progress = {};
  for (const [key, step] of Object.entries(progress)) {
    if (!active.has(key.slice(0, key.lastIndexOf('/') + 1))) {
      changed = true;
      continue;
    }
    if (step.deadline && step.deadline <= now) {
      next[key] = { checked: true, label: step.label };
      changed = completed = true;
    } else next[key] = step;
  }
  return { progress: changed ? next : progress, completed };
}

export function timerText(step: Step, now: number) {
  if (step.checked) return 'Done';
  const seconds = Math.ceil(Math.max(0, step.paused ?? ((step.deadline ?? now) - now)) / 1000);
  return Math.floor(seconds / 60) + ':' + String(seconds % 60).padStart(2, '0');
}
