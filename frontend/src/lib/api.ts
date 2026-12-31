let reachable = true;

export const isReachable = () => reachable && navigator.onLine;

function setReachable(value: boolean) {
  if (value === reachable) return;
  reachable = value;
  window.dispatchEvent(new Event('bar-connection'));
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const opts: RequestInit = {
    method,
    headers: { 'Content-Type': 'application/json' },
  };
  if (body !== undefined) {
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(path, opts).catch(() => {
    setReachable(false);
    throw new Error(method === 'GET' ? 'Home Bar is unavailable.' :
      'Couldn’t confirm this change. Check the current status before trying again.');
  });
  setReachable(true);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = Array.isArray(err.detail)
      ? err.detail.map((item: { msg: string }) => item.msg).join('. ')
      : err.detail;
    throw new Error(detail || res.statusText);
  }
  return res.json();
}

const api = {
  get: <T>(path: string) => request<T>('GET', path),
  post: <T>(path: string, body?: unknown) => request<T>('POST', path, body),
  put: <T>(path: string, body?: unknown) => request<T>('PUT', path, body),
  patch: <T>(path: string, body?: unknown) => request<T>('PATCH', path, body),
  delete: <T>(path: string) => request<T>('DELETE', path),
};

export default api;
