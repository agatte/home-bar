import { useState, useSyncExternalStore } from 'react';
import { install, installState, subscribe } from '../lib/install';

export default function InstallCard({ url }: { url?: string | null }) {
  const mode = useSyncExternalStore(subscribe, installState);
  const [failed, setFailed] = useState(false);
  const apple = /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  return <section className="glass-card p-4 sm:p-8 mb-6" aria-labelledby="install-heading">
    <div className="flex gap-4 items-center">
      <img src="/bar-192.png" width="56" height="56" alt="" className="rounded-xl" />
      <div><h2 id="install-heading" className="text-2xl">{mode === 'installed' ? 'Home Bar installed' : 'Install Home Bar'}</h2>
        <p className="text-sm text-[var(--text-muted)]">Opens in Discover · Home Wi-Fi required</p>
      </div>
    </div>
    {mode !== 'installed' && <div className="mt-4 text-sm">
      {mode === 'insecure' ? url ?
        <a className="bar-btn primary" href={url}>Open secure Home Bar</a> :
        <p>Installation needs a trusted HTTPS address on your home network. You can keep using this tab.</p>
        : mode === 'prompt' ? <button className="bar-btn primary" onClick={() => install().catch(() => setFailed(true))}>Install app</button>
        : mode === 'failed' ? <p role="alert">Couldn’t prepare installation. Check your connection and reload.</p>
        : apple ? <p>In Safari, tap <b>Share</b> → <b>Add to Home Screen</b>. Enable <b>Open as Web App</b> if shown, then tap <b>Add</b>.</p>
        : <p>Use your browser’s <b>Install app</b> or <b>Add to Home screen</b> option. In Safari on Mac, choose <b>File → Add to Dock</b>.</p>}
      {failed && <p role="alert">The install prompt closed. Try the browser menu.</p>}
    </div>}
  </section>;
}
