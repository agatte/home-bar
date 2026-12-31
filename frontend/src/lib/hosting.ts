// Use the browser-facing host, never a private server configuration URL.
export function hostingUrl() {
  const url = new URL('/quiet-atlas/household#bar-heading', window.location.origin);
  if (!['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) url.protocol = 'https:';
  url.port = url.protocol === 'https:' ? '8443' : '8000';
  return url;
}

export function guestWifiUrl() {
  const invite = hostingUrl();
  invite.searchParams.set('invite', 'wifi');
  invite.hash = 'household-guests';
  return invite.href;
}
