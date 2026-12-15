// The fetch that the loaders use in production: Node's fetch has no timeout of its own, so a
// stalled host would keep an API request open until the function itself times out.

import type { Fetch } from './types.ts';

const FETCH_TIMEOUT_MS = 15 * 1000;

function fetchWithTimeout(timeoutMs = FETCH_TIMEOUT_MS): Fetch {
    return url => fetch(url, { signal: AbortSignal.timeout(timeoutMs) });
}

export { fetchWithTimeout, FETCH_TIMEOUT_MS };
