import { initializeApp } from 'firebase-admin/app';
import { getAuth } from 'firebase-admin/auth';
import { getFirestore, Timestamp } from 'firebase-admin/firestore';
import { setGlobalOptions } from 'firebase-functions/v2';
import { onCall, onRequest, HttpsError, type CallableRequest } from 'firebase-functions/v2/https';
import * as logger from 'firebase-functions/logger';

import { createApi } from './lib/api.ts';
import { createCatalogLoader } from './lib/catalog.ts';
import { createSemestersLoader } from './lib/semesters.ts';
import { createFirestoreStore } from './lib/firestore-store.ts';
import { generateApiKey, hashApiKey, apiKeyHint } from './lib/keys.ts';
import { createRateLimiter } from './lib/rate-limit.ts';
import { parseAllowedOrigins, corsOriginHeaders } from './lib/cors.ts';

initializeApp();
setGlobalOptions({ maxInstances: 10 });

const db = getFirestore();

const handleApiRequest = createApi({
    store: createFirestoreStore(db, getAuth()),
    loadCatalog: createCatalogLoader(fetch, Date.now),
    loadSemesters: createSemestersLoader(fetch, Date.now),
    nowSeconds: () => Math.round(Date.now() / 1000),
    logError: error => logger.error(error)
});

// The schedule API, authenticated with a personal API key. See docs/API.md.
const allowedOrigins = parseAllowedOrigins(process.env.API_ALLOWED_ORIGINS);

export const api = onRequest({ cors: false }, async (req, res) => {
    // Keys are sent in a header, never as cookies, so any origin may call the API, unless
    // API_ALLOWED_ORIGINS limits them.
    res.set(corsOriginHeaders(allowedOrigins, req.headers.origin));
    res.set('Access-Control-Allow-Headers', 'Authorization, X-API-Key, Content-Type');
    res.set('Access-Control-Allow-Methods', 'GET, POST, PUT, PATCH, DELETE, OPTIONS');
    res.set('Access-Control-Expose-Headers', 'RateLimit-Limit, RateLimit-Remaining, RateLimit-Reset, Retry-After');
    res.set('Cache-Control', 'no-store');
    if (req.method === 'OPTIONS') {
        res.status(204).end();
        return;
    }

    const response = await handleApiRequest({
        method: req.method,
        path: req.path,
        query: req.query,
        headers: req.headers,
        body: req.body
    });

    res.set(response.headers || {});
    if (response.body === undefined) {
        res.status(response.status).end();
    } else {
        res.status(response.status).json(response.body);
    }
});

// API key management for the signed-in user, called from the site. Each user has at most one key.

// Creating and revoking keys is rare, so a few attempts a minute are plenty.
const keyChangeLimiter = createRateLimiter({ limit: 5, windowMs: 60 * 1000 });

function requireUid(request: CallableRequest): string {
    if (!request.auth) {
        throw new HttpsError('unauthenticated', 'Sign in to manage your API key.');
    }
    return request.auth.uid;
}

function limitKeyChanges(uid: string) {
    const usage = keyChangeLimiter.take(uid);
    if (!usage.allowed) {
        throw new HttpsError(
            'resource-exhausted',
            'Too many API key changes, try again in ' + usage.resetSeconds + ' seconds.'
        );
    }
}

function ownerRef(uid: string) {
    return db.collection('apiKeyOwners').doc(uid);
}

function timestampMillis(value: Timestamp | undefined | null): number | null {
    return value ? value.toMillis() : null;
}

export const apiKeyStatus = onCall(async request => {
    const uid = requireUid(request);
    const owner = await ownerRef(uid).get();
    if (!owner.exists) {
        return { exists: false };
    }
    const key = await db.collection('apiKeys').doc(owner.get('hash')).get();
    return {
        exists: true,
        hint: owner.get('hint'),
        createdAt: timestampMillis(owner.get('createdAt')),
        lastUsedAt: key.exists ? timestampMillis(key.get('lastUsedAt')) : null
    };
});

// Creates the user's key, replacing (and revoking) the previous one. The key is returned only here.
export const apiKeyCreate = onCall(async request => {
    const uid = requireUid(request);
    limitKeyChanges(uid);
    const key = generateApiKey();
    const hash = hashApiKey(key);
    const createdAt = Timestamp.now();

    await db.runTransaction(async transaction => {
        const owner = await transaction.get(ownerRef(uid));
        if (owner.exists) {
            transaction.delete(db.collection('apiKeys').doc(owner.get('hash')));
        }
        transaction.create(db.collection('apiKeys').doc(hash), { uid: uid, createdAt: createdAt });
        transaction.set(ownerRef(uid), { hash: hash, hint: apiKeyHint(key), createdAt: createdAt });
    });

    return { key: key, hint: apiKeyHint(key), createdAt: createdAt.toMillis() };
});

export const apiKeyRevoke = onCall(async request => {
    const uid = requireUid(request);
    limitKeyChanges(uid);
    await db.runTransaction(async transaction => {
        const owner = await transaction.get(ownerRef(uid));
        if (owner.exists) {
            transaction.delete(db.collection('apiKeys').doc(owner.get('hash')));
            transaction.delete(ownerRef(uid));
        }
    });
    return { exists: false };
});
