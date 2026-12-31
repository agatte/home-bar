type InstallEvent = Event & { prompt: () => Promise<unknown> };
let promptEvent: InstallEvent | null = null;
let installed = false;
let workerFailed = false;
let update = false;
const notify = () => window.dispatchEvent(new Event('homebar-install'));
const standalone = matchMedia('(display-mode: standalone)');

export function installState() {
  if (installed || standalone.matches || (navigator as Navigator & { standalone?: boolean }).standalone) return 'installed';
  if (!window.isSecureContext) return 'insecure';
  if (workerFailed) return 'failed';
  return promptEvent ? 'prompt' : 'manual';
}

export function subscribe(listener: () => void) {
  window.addEventListener('homebar-install', listener);
  standalone.addEventListener('change', listener);
  return () => {
    window.removeEventListener('homebar-install', listener);
    standalone.removeEventListener('change', listener);
  };
}

export const hasUpdate = () => update;

export async function install() {
  const event = promptEvent;
  promptEvent = null;
  notify();
  await event?.prompt();
}

export function startInstallation() {
  if (!window.isSecureContext) return;
  window.addEventListener('beforeinstallprompt', event => {
    event.preventDefault();
    promptEvent = event as InstallEvent;
    notify();
  });
  window.addEventListener('appinstalled', () => {
    installed = true;
    promptEvent = null;
    notify();
  });
  const link = document.createElement('link');
  link.rel = 'manifest';
  link.href = '/manifest.webmanifest';
  document.head.append(link);
  if (!import.meta.env.PROD || !('serviceWorker' in navigator)) return;
  navigator.serviceWorker.register('/sw.js', { updateViaCache: 'none' }).catch(() => {
    workerFailed = true;
    notify();
  });

  // A deployed build gets a different Vite entry. Never reload an open ticket or editor.
  const script = 'script[type="module"][src]';
  const entry = document.querySelector(script)?.getAttribute('src');
  async function checkBuild() {
    if (!entry || update || document.hidden || !navigator.onLine) return;
    try {
      const response = await fetch('/index.html', { cache: 'no-store' });
      if (!response.ok) return;
      const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
      const next = doc.querySelector(script)?.getAttribute('src');
      if (next?.startsWith('/assets/') && next !== entry) {
        update = true;
        notify();
      }
    } catch { /* Keep the open page intact while disconnected. */ }
  }
  document.addEventListener('visibilitychange', checkBuild);
  window.addEventListener('online', checkBuild);
  window.setInterval(checkBuild, 15 * 60 * 1000);
}
