import { useEffect, useRef } from 'react';
import type { Service } from '../hooks/useService';
import type { Technique } from '../lib/technique';
import { timerText } from '../lib/prep';

export default function StepTimer({ service, stepKey, technique }: {
  service: Service; stepKey: string; technique: Technique;
}) {
  const step = service.progress[stepKey];
  const { label, durationSec } = technique;
  const running = !!step?.deadline;
  const paused = !!step?.paused;
  const action = running ? 'Pause' : paused ? 'Resume' : step?.checked ? 'Restart' : 'Start';
  const remaining = running ? Math.max(0, step.deadline! - service.now) : step?.paused ?? 0;
  const fraction = remaining / (durationSec * 1000);
  const press = useRef<number | undefined>(undefined);
  useEffect(() => () => window.clearTimeout(press.current), []);
  const resetByHold = useRef(false);
  const reset = () => service.stepAction(stepKey, 'reset');
  const release = () => window.clearTimeout(press.current);

  return <div className="timer-controls">
    <button type="button" className="prep-timer" aria-label={action + ' ' + label + ' timer'}
      onPointerDown={() => {
        resetByHold.current = false;
        press.current = window.setTimeout(() => { resetByHold.current = true; reset(); }, 600);
      }}
      onPointerUp={release} onPointerCancel={release} onPointerLeave={release}
      onContextMenu={e => e.preventDefault()}
      onClick={event => {
        if (event.detail && resetByHold.current) return;
        service.stepAction(stepKey, running ? 'pause' : 'start', technique);
      }}>
      <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2">
        <circle cx="12" cy="12" r="10" opacity=".3" />
        <circle cx="12" cy="12" r="10" pathLength="1" strokeDasharray="1" transform="rotate(-90 12 12)"
          strokeDashoffset={running || paused ? 1 - fraction : 0} />
        {running ? <path d="M10 8v8m4-8v8" /> : <path d="M10 8l6 4-6 4z" />}
      </svg>
      {action} · {running || paused ? timerText(step, service.now) : label + ' ' + durationSec + 's'}
    </button>
    {(running || paused || step?.checked) && <button type="button" className="timer-reset" onClick={reset}>Reset</button>}
  </div>;
}
