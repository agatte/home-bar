import test from 'node:test';
import assert from 'node:assert/strict';
import { detectTechnique } from '../src/lib/technique.ts';
import { parseSteps } from '../src/lib/recipe.ts';
import { reconcile, ticketKey, timerText, updateStep } from '../src/lib/prep.ts';

const shake = { label: 'Shake', durationSec: 15 };
const ticket = { session_id: 5, id: 12, recipe_id: 7, created_at: '2026-01-01', status: 'making' };
const first = ticketKey(ticket) + '0';

test('preserve short instructions, numbers and explicit timing', () => {
  assert.deepEqual(parseSteps('1. Add 1.5 oz. 2. Shake for 8 seconds. 3. Serve.'),
    ['Add 1.5 oz.', 'Shake for 8 seconds.', 'Serve.']);
  assert.deepEqual(parseSteps('Stir for 7 seconds.'), ['Stir for 7 seconds.']);
  assert.deepEqual(parseSteps('Step 1: Shake\nStep 2: Strain'), ['Shake', 'Strain']);
  assert.equal(detectTechnique('Stir for 8 seconds.').durationSec, 8);
  assert.equal(detectTechnique('10–12 secs of shaking').durationSec, 12);
  assert.equal(detectTechnique('A 20-second blend').durationSec, 20);
  assert.equal(detectTechnique('Rest for 2 minutes.').durationSec, 120);
  assert.equal(detectTechnique('Muddle gently').durationSec, 10);
  assert.equal(detectTechnique('Strain.'), null);
});

test('pause, reload and resume preserve the exact remainder', () => {
  const running = updateStep(undefined, 'start', 1000, shake);
  const paused = updateStep(running, 'pause', 5400);
  const saved = JSON.parse(JSON.stringify({ [first]: paused }));
  assert.equal(reconcile(saved, [ticket], 60000).completed, false);
  assert.equal(timerText(paused, 60000), '0:11');
  const resumed = updateStep(saved[first], 'start', 60000, shake);
  assert.equal(resumed.deadline, 70600);
  const done = reconcile({ [first]: resumed }, [ticket], 70600);
  assert.equal(done.completed, true);
  assert.equal(done.progress[first].checked, true);
  assert.equal(reconcile(done.progress, [ticket], 75000).completed, false);
  assert.deepEqual(updateStep(resumed, 'reset', 60100), { checked: false });
});

test('two tickets for one recipe keep independent clocks and discard inactive steps', () => {
  const second = { ...ticket, id: 13 };
  const key = ticketKey(second) + '0';
  const progress = {
    [first]: updateStep(undefined, 'start', 1000, shake),
    [key]: updateStep(undefined, 'start', 5000, shake),
  };
  const after = reconcile(progress, [ticket, second], 17000);
  assert.equal(after.progress[first].checked, true);
  assert.equal(timerText(after.progress[key], 17000), '0:03');
  assert.deepEqual(reconcile(progress, [{ ...ticket, status: 'ready' }], 30000),
    { progress: {}, completed: false });
  assert.deepEqual(reconcile(progress, [{ ...ticket, session_id: 6 }], 30000).progress, {});
});

test('checking a running step manually cancels the countdown without another alert', () => {
  const running = updateStep(undefined, 'start', 1000, shake);
  const checked = updateStep(running, 'toggle', 2500);
  assert.deepEqual(checked, { checked: true });
  assert.equal(reconcile({ [first]: checked }, [ticket], 20000).completed, false);
  assert.equal(updateStep(checked, 'toggle', 20000).checked, false);
});
