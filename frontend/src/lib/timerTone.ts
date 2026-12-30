let audioCtx: AudioContext | null = null;

export function enableTone() {
  try {
    const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
    if (!Ctx) return;
    if (!audioCtx) audioCtx = new Ctx();
    void audioCtx.resume().catch(() => {});
  } catch { /* Visual completion still works without sound. */ }
}

export function playTimerTone() {
  try {
    const ctx = audioCtx;
    if (!ctx) return;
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
