// No response cache or background sync. Only handle failed host navigations.
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
self.addEventListener('fetch', event => {
  const { request } = event;
  if (request.method !== 'GET' || request.mode !== 'navigate') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin ||
      !/^\/(?:suggestions|inventory|recipes(?:\/[^/]+)?|settings|orders|plan|bartender)?\/?$/.test(url.pathname)) return;
  event.respondWith(fetch(request).catch(() => new Response(`<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Home Bar · Offline</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#1c161c">
<style>
body{display:grid;place-items:center;min-height:100svh;background:#161217;color:#fff2df;font:17px/1.5 system-ui;margin:0}
main{max-width:25rem;padding:28px}h1{font:36px Georgia}small{color:#f1bf80;letter-spacing:.2em}
a{display:inline-block;color:#211721;background:#f1bf80;font-weight:600;padding:13px 24px;border-radius:12px;text-decoration:none}
</style></head><body><main><small>HOME BAR</small><h1>Can’t reach your bar</h1>
<p>Connect to your home Wi-Fi and check that Home Bar is running. Changes aren’t queued offline.</p>
<a href="">Try again</a></main></body></html>`,
    { headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' } })));
});
