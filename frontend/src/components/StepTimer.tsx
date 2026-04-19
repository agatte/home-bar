import { useEffect, useRef, useState } from 'react';

interface StepTimerProps {
  durationSec: number;
  label: string;
  accentColor: string;
  onComplete: () => void;
  resetKey: string | number;
}

type Phase = 'idle' | 'running' | 'paused' | 'done';

let audioCtx: AudioContext | null = null;

function playTimerTone() {
  try {
    const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!Ctx) return;
    if (!audioCtx) audioCtx = new Ctx();
    const ctx = audioCtx;
    const beep = (freq: number, startAt: number, durationSec: number) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0, ctx.currentTime + startAt);
      gain.gain.linearRampToValueAtTime(0.25, ctx.currentTime + startAt + 0.01);
      gain.gain.linearRampToValueAtTime(0, ctx.currentTime + startAt + durationSec);
      osc.connect(gain).connect(ctx.destination);
      osc.start(ctx.currentTime + startAt);
      osc.stop(ctx.currentTime + startAt + durationSec);
    };
    beep(880, 0, 0.2);
    beep(660, 0.22, 0.2);
  } catch {
    /* ignore — audio unavailable */
  }
}

function formatTime(sec: number): string {
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

export default function StepTimer({
  durationSec,
  label,
  accentColor,
  onComplete,
  resetKey,
}: StepTimerProps) {
  const [phase, setPhase] = useState<Phase>('idle');
  const [elapsed, setElapsed] = useState(0);
  const tickRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const startRef = useRef<number>(0);
  const baselineRef = useRef<number>(0);
  const longPressTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const longPressedRef = useRef(false);

  // Reset when parent signals a new context (e.g., different order)
  useEffect(() => {
    if (tickRef.current) { clearInterval(tickRef.current); tickRef.current = null; }
    setPhase('idle');
    setElapsed(0);
    baselineRef.current = 0;
  }, [resetKey]);

  useEffect(() => {
    return () => {
      if (tickRef.current) clearInterval(tickRef.current);
      if (longPressTimerRef.current) clearTimeout(longPressTimerRef.current);
    };
  }, []);

  const start = () => {
    startRef.current = Date.now();
    setPhase('running');
    tickRef.current = setInterval(() => {
      const currentElapsed = baselineRef.current + (Date.now() - startRef.current) / 1000;
      if (currentElapsed >= durationSec) {
        if (tickRef.current) { clearInterval(tickRef.current); tickRef.current = null; }
        setElapsed(durationSec);
        setPhase('done');
        playTimerTone();
        onComplete();
      } else {
        setElapsed(currentElapsed);
      }
    }, 100);
  };

  const pause = () => {
    if (tickRef.current) { clearInterval(tickRef.current); tickRef.current = null; }
    baselineRef.current = elapsed;
    setPhase('paused');
  };

  const reset = () => {
    if (tickRef.current) { clearInterval(tickRef.current); tickRef.current = null; }
    baselineRef.current = 0;
    setElapsed(0);
    setPhase('idle');
  };

  // Mouse/touch press handlers — long-press to reset, short-press to toggle start/pause
  const handlePressStart = () => {
    longPressedRef.current = false;
    longPressTimerRef.current = setTimeout(() => {
      longPressedRef.current = true;
      reset();
    }, 500);
  };

  const handlePressEnd = () => {
    if (longPressTimerRef.current) { clearTimeout(longPressTimerRef.current); longPressTimerRef.current = null; }
    if (longPressedRef.current) return;
    if (phase === 'idle' || phase === 'done') {
      reset();
      // next tick — start with elapsed=0
      setTimeout(start, 0);
    } else if (phase === 'running') {
      pause();
    } else if (phase === 'paused') {
      start();
    }
  };

  const handlePressCancel = () => {
    if (longPressTimerRef.current) { clearTimeout(longPressTimerRef.current); longPressTimerRef.current = null; }
    longPressedRef.current = false;
  };

  const remaining = Math.max(0, durationSec - elapsed);
  const progress = Math.min(1, elapsed / durationSec); // 0..1

  // SVG circle geometry
  const size = 28;
  const stroke = 2.5;
  const r = (size - stroke) / 2;
  const circ = 2 * Math.PI * r;
  const offset = circ * (1 - progress);

  const dim = phase === 'done';
  const active = phase === 'running' || phase === 'paused';

  const display =
    phase === 'idle' ? `Start ${durationSec}s` :
    phase === 'done' ? `${durationSec}s` :
    formatTime(remaining);

  return (
    <button
      type="button"
      aria-label={`${label} timer`}
      onMouseDown={handlePressStart}
      onMouseUp={handlePressEnd}
      onMouseLeave={handlePressCancel}
      onTouchStart={handlePressStart}
      onTouchEnd={handlePressEnd}
      onTouchCancel={handlePressCancel}
      onContextMenu={(e) => e.preventDefault()}
      className="inline-flex items-center gap-2.5 px-3.5 h-11 rounded-full border cursor-pointer transition-all active:scale-[0.98] select-none"
      style={{
        borderColor: active ? accentColor : `${accentColor}40`,
        background: active ? `${accentColor}18` : 'var(--bg-surface)',
        color: dim ? 'var(--text-muted)' : 'var(--text-primary)',
        opacity: dim ? 0.55 : 1,
      }}
    >
      <svg width={size} height={size} className="shrink-0">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={`${accentColor}30`}
          strokeWidth={stroke}
        />
        {active && (
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            stroke={accentColor}
            strokeWidth={stroke}
            strokeLinecap="round"
            strokeDasharray={circ}
            strokeDashoffset={offset}
            transform={`rotate(-90 ${size / 2} ${size / 2})`}
            style={{ transition: 'stroke-dashoffset 100ms linear' }}
          />
        )}
        <text
          x={size / 2}
          y={size / 2 + 1}
          textAnchor="middle"
          dominantBaseline="middle"
          fontSize="13"
          fill={active ? accentColor : dim ? 'currentColor' : accentColor}
        >
          {phase === 'done' ? '\u2713' : '\u23F1'}
        </text>
      </svg>
      <span className="text-sm font-medium tracking-tight tabular-nums">
        {label} &middot; {display}
      </span>
      {phase === 'running' && (
        <span className="text-xs" style={{ color: accentColor }}>&#10073;&#10073;</span>
      )}
      {phase === 'paused' && (
        <span className="text-xs" style={{ color: accentColor }}>&#9654;</span>
      )}
    </button>
  );
}
