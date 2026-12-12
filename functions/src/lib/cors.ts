// Which origins may call the API from a browser. Keys are sent in a header, never as cookies,
// so by default any origin may. Setting API_ALLOWED_ORIGINS to a comma-separated list of
// origins (such as "https://cheesefork.cf,https://example.org") limits browsers to those;
// requests that aren't from a browser aren't affected, since CORS only binds browsers.

function parseAllowedOrigins(value: string | undefined): string[] | null {
    const origins = (value || '')
        .split(',')
        .map(origin => origin.trim().replace(/\/+$/, ''))
        .filter(origin => origin !== '');
    return origins.length > 0 && !origins.includes('*') ? origins : null;
}

// The headers for the origin of a request: Access-Control-Allow-Origin, and Vary when the
// answer depends on the origin. With a list and an origin that isn't on it, there are none,
// so the browser refuses to give the response to the page.
function corsOriginHeaders(allowed: string[] | null, origin: string | undefined): Record<string, string> {
    if (!allowed) {
        return { 'Access-Control-Allow-Origin': '*' };
    }
    const headers: Record<string, string> = { Vary: 'Origin' };
    if (origin && allowed.includes(origin)) {
        headers['Access-Control-Allow-Origin'] = origin;
    }
    return headers;
}

export { parseAllowedOrigins, corsOriginHeaders };
