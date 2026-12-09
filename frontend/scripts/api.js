const apiPort = '5000';
const previewPorts = new Set(['5500', '5501', '8000']);
const isLocalPreview = location.protocol === 'http:' &&
  ['localhost', '127.0.0.1'].includes(location.hostname) && previewPorts.has(location.port);

let apiOrigin;

async function resolveOrigin() {
  if (!isLocalPreview) return location.origin;

  // A proxy or a custom FastAPI launch can also serve the app on a preview port.
  const health = await fetch(new URL('/api/health', location.origin), {
    cache: 'no-store',
    signal: AbortSignal.timeout(4000)
  }).catch(() => null);
  if (health?.headers.get('content-type')?.includes('application/json') && health.status !== 404) {
    return location.origin;
  }

  const localAPI = new URL(location.origin);
  localAPI.port = apiPort;
  return localAPI.origin;
}

function describeError(result) {
  if (Array.isArray(result?.detail)) {
    return result.detail.map(issue => {
      const field = issue.loc.slice(1).join('.');
      return field ? `${field}: ${issue.msg}` : issue.msg;
    }).join(' · ');
  }
  return result?.message || result?.detail || result?.error;
}

export async function requestAPI(path, { params, body, signal, downloadType } = {}) {
  const origin = await (apiOrigin ??= resolveOrigin());
  const url = new URL('/api' + path, origin);
  if (params) url.search = new URLSearchParams(params);

  const write = body !== undefined;
  const deadline = AbortSignal.timeout(downloadType ? 60000 : 20000);
  const headers = { Accept: downloadType || 'application/json' };
  if (write) headers['Content-Type'] = 'application/json';
  let response;
  try {
    response = await fetch(url, {
      method: write ? 'POST' : 'GET',
      headers,
      body: write ? JSON.stringify(body) : undefined,
      cache: 'no-store',
      signal: signal ? AbortSignal.any([signal, deadline]) : deadline
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    if (downloadType) throw new Error('The download could not be completed. Try again.');
    if (write) {
      throw new Error('The save could not be confirmed. Check the record before submitting again.');
    }
    if (deadline.aborted) throw new Error('The API took too long to respond. Try again.');
    const hint = ['localhost', '127.0.0.1'].includes(location.hostname)
      ? ' Start the server with python backend/app.py.'
      : '';
    throw new Error(`Could not reach the IP Management API at ${origin}.${hint}`);
  }

  if (downloadType && response.ok && response.headers.get('content-type')?.split(';')[0] === downloadType) {
    return response.blob();
  }

  const result = await response.json().catch(() => null);
  if (!result || typeof result !== 'object') {
    if (response.status === 401) throw new Error('Sign in to the IP Portfolio server.');
    if (downloadType) throw new Error('The server did not return a download.');
    if (write) throw new Error('The API returned an unexpected response. Check the record before submitting again.');
    const hint = isLocalPreview ? ' Open the portfolio from http://127.0.0.1:5000/.' : '';
    throw new Error(`Expected an API response from ${origin} (HTTP ${response.status}).${hint}`);
  }

  if (!response.ok || result.error || result.success === false) {
    throw new Error(describeError(result) || `Request failed (HTTP ${response.status}).`);
  }
  if (downloadType) throw new Error('The server did not return a download.');
  return result;
}
