import type { KeyboardEvent } from 'react';

// Scope Enter to a specific group. Never advance while composing text or editing notes.
export function nextField(event: KeyboardEvent<HTMLElement>) {
  const input = event.target;
  if (!(input instanceof HTMLInputElement) || event.key !== 'Enter' || event.nativeEvent.isComposing ||
    input.enterKeyHint !== 'next' || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  event.preventDefault();
  const fields = Array.from(event.currentTarget.querySelectorAll<HTMLElement>(
    'input:not([type=range],[type=checkbox]),textarea'
  )).filter(field => field.getClientRects().length && !field.matches(':disabled'));
  const index = fields.indexOf(input);
  if (index >= 0) fields[index + 1]?.focus();
}
