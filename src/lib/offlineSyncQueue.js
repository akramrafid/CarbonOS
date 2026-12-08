// Offline-first field capture queue for low-connectivity CHT Biochar and Forestry surveys.
// Computes deterministic SHA-256 digests client-side at capture time using WebCrypto.

const DEFAULT_STORAGE_KEY = 'carbonos.dmrv.offline_field_queue.v1';
const DEFAULT_DB_NAME = 'carbonos_dmrv_field_db';
const DEFAULT_STORE_NAME = 'capture_queue';

export function canonicalizeJson(value) {
  if (value === null || typeof value !== 'object') {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => canonicalizeJson(item)).join(',')}]`;
  }
  const keys = Object.keys(value).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalizeJson(value[k])}`).join(',')}}`;
}

function toUint8Array(input) {
  if (input instanceof Uint8Array) return input;
  if (input instanceof ArrayBuffer) return new Uint8Array(input);
  if (typeof input === 'string') return new TextEncoder().encode(input);
  return new TextEncoder().encode(canonicalizeJson(input));
}

export async function sha256Hex(input) {
  const bytes = toUint8Array(input);
  const subtle = globalThis?.crypto?.subtle;
  if (!subtle) {
    throw new Error('WebCrypto SubtleCrypto is unavailable in this environment.');
  }
  const hashBuf = await subtle.digest('SHA-256', /** @type {BufferSource} */ (bytes));
  return Array.from(new Uint8Array(hashBuf))
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
}

function createId() {
  if (globalThis?.crypto?.randomUUID) {
    return `q-${globalThis.crypto.randomUUID()}`;
  }
  return `q-${Date.now()}-${Math.random().toString(16).slice(2, 10)}`;
}

function createLocalStorageAdapter(storageKey) {
  let memoryFallback = [];
  return {
    backend: 'localStorage',
    async loadAll() {
      try {
        if (typeof globalThis.localStorage !== 'undefined') {
          const raw = globalThis.localStorage.getItem(storageKey);
          return raw ? JSON.parse(raw) : [];
        }
      } catch {
        // Fallback to memory array when storage quota or private mode blocks access.
      }
      return [...memoryFallback];
    },
    async saveAll(items) {
      memoryFallback = [...items];
      try {
        if (typeof globalThis.localStorage !== 'undefined') {
          globalThis.localStorage.setItem(storageKey, JSON.stringify(items));
        }
      } catch {
        // Retain in-memory state if localStorage quota is exhausted.
      }
    },
  };
}

function createIndexedDbAdapter(dbName, storeName, fallbackAdapter) {
  if (typeof globalThis.indexedDB === 'undefined') {
    return fallbackAdapter;
  }

  const openDb = () => new Promise((resolve, reject) => {
    try {
      const req = globalThis.indexedDB.open(dbName, 1);
      req.onupgradeneeded = () => {
        const db = req.result;
        if (!db.objectStoreNames.contains(storeName)) {
          db.createObjectStore(storeName, { keyPath: 'id' });
        }
      };
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error || new Error('IndexedDB open failed'));
    } catch (err) {
      reject(err);
    }
  });

  return {
    backend: 'indexedDB',
    async loadAll() {
      try {
        const db = await openDb();
        return await new Promise((resolve, reject) => {
          const tx = db.transaction(storeName, 'readonly');
          const req = tx.objectStore(storeName).getAll();
          req.onsuccess = () => resolve(req.result || []);
          req.onerror = () => reject(req.error);
        });
      } catch {
        return fallbackAdapter.loadAll();
      }
    },
    async saveAll(items) {
      try {
        const db = await openDb();
        await new Promise((resolve, reject) => {
          const tx = db.transaction(storeName, 'readwrite');
          const store = tx.objectStore(storeName);
          store.clear();
          for (const item of items) {
            store.put(item);
          }
          tx.oncomplete = () => resolve();
          tx.onerror = () => reject(tx.error);
        });
      } catch {
        await fallbackAdapter.saveAll(items);
      }
    },
  };
}

export function createMemoryStoreAdapter() {
  let records = [];
  return {
    backend: 'memory',
    async loadAll() {
      return records.map((r) => ({ ...r }));
    },
    async saveAll(items) {
      records = items.map((r) => ({ ...r }));
    },
  };
}

export function createOfflineSyncQueue({
  storageKey = DEFAULT_STORAGE_KEY,
  dbName = DEFAULT_DB_NAME,
  storeName = DEFAULT_STORE_NAME,
  storeAdapter = null,
} = {}) {
  const fallback = createLocalStorageAdapter(storageKey);
  const adapter = storeAdapter || createIndexedDbAdapter(dbName, storeName, fallback);

  async function list({ domain = null, status = null } = {}) {
    const items = await adapter.loadAll();
    return items
      .filter((item) => (!domain || item.domain === domain) && (!status || item.status === status))
      .sort((a, b) => String(a.captured_at).localeCompare(String(b.captured_at)));
  }

  async function enqueue({
    domain,
    endpoint,
    method = 'POST',
    payload,
    attachmentBytes = null,
    deviceId = 'field-web-client',
    gpsLat = null,
    gpsLng = null,
  }) {
    if (!domain || !endpoint || payload == null) {
      throw new Error('domain, endpoint, and payload are required to enqueue offline field capture.');
    }
    const payloadHash = await sha256Hex(payload);
    const attachmentHash = attachmentBytes ? await sha256Hex(attachmentBytes) : null;
    const items = await adapter.loadAll();

    // Idempotent guard: avoid duplicate pending records for the same endpoint + canonical payload hash.
    const existing = items.find(
      (i) => i.endpoint === endpoint && i.payload_sha256 === payloadHash && i.status === 'PENDING',
    );
    if (existing) {
      return { record: existing, deduplicated: true };
    }

    const record = {
      id: createId(),
      domain,
      endpoint,
      method: method.toUpperCase(),
      payload,
      payload_sha256: payloadHash,
      attachment_sha256: attachmentHash,
      captured_at: new Date().toISOString(),
      device_id: deviceId,
      gps_lat: gpsLat,
      gps_lng: gpsLng,
      status: 'PENDING',
      retry_count: 0,
      last_error: null,
      synced_at: null,
      server_response: null,
    };

    items.push(record);
    await adapter.saveAll(items);
    return { record, deduplicated: false };
  }

  async function flush(senderFn, { maxRetries = 3, domain = null } = {}) {
    if (typeof senderFn !== 'function') {
      throw new Error('flush requires a senderFn(record, headers) callback.');
    }
    const items = await adapter.loadAll();
    const summary = { processed: 0, synced: 0, conflicts: 0, deferred: 0, failed: 0 };

    for (let idx = 0; idx < items.length; idx += 1) {
      const item = items[idx];
      if (domain && item.domain !== domain) continue;
      if (item.status !== 'PENDING') continue;

      summary.processed += 1;
      const headers = {
        'Idempotency-Key': item.payload_sha256,
        'X-Client-SHA256': item.payload_sha256,
      };
      if (item.attachment_sha256) {
        headers['X-Attachment-SHA256'] = item.attachment_sha256;
      }

      try {
        const res = await senderFn(item, headers);
        if (res && res.ok) {
          items[idx] = {
            ...item,
            status: 'SYNCED',
            synced_at: new Date().toISOString(),
            last_error: null,
            server_response: res.data ?? null,
          };
          summary.synced += 1;
        } else if (res && res.status === 409) {
          items[idx] = {
            ...item,
            status: 'CONFLICT',
            last_error: res.error || 'Server conflict (409) — requires manual reconciliation.',
          };
          summary.conflicts += 1;
        } else {
          const nextRetry = item.retry_count + 1;
          const isTerminal = nextRetry >= maxRetries || (res && res.status >= 400 && res.status < 500);
          items[idx] = {
            ...item,
            retry_count: nextRetry,
            status: isTerminal ? 'FAILED' : 'PENDING',
            last_error: res?.error || `Sync failed (HTTP ${res?.status ?? 'unknown'})`,
          };
          if (isTerminal) summary.failed += 1;
          else summary.deferred += 1;
        }
      } catch (err) {
        const nextRetry = item.retry_count + 1;
        const isTerminal = nextRetry >= maxRetries;
        items[idx] = {
          ...item,
          retry_count: nextRetry,
          status: isTerminal ? 'FAILED' : 'PENDING',
          last_error: err?.message || 'Network unavailable during sync.',
        };
        if (isTerminal) summary.failed += 1;
        else summary.deferred += 1;
      }
    }

    await adapter.saveAll(items);
    return summary;
  }

  async function resolveConflict(id, { action, patchedPayload = null }) {
    const items = await adapter.loadAll();
    const idx = items.findIndex((i) => i.id === id);
    if (idx === -1) throw new Error(`Queued capture '${id}' not found.`);

    if (action === 'DISCARD') {
      const [removed] = items.splice(idx, 1);
      await adapter.saveAll(items);
      return { action: 'DISCARD', record: removed };
    }

    if (action === 'RETRY') {
      const nextPayload = patchedPayload ?? items[idx].payload;
      const nextHash = await sha256Hex(nextPayload);
      items[idx] = {
        ...items[idx],
        payload: nextPayload,
        payload_sha256: nextHash,
        status: 'PENDING',
        retry_count: 0,
        last_error: null,
      };
      await adapter.saveAll(items);
      return { action: 'RETRY', record: items[idx] };
    }

    throw new Error(`Unsupported conflict resolution action '${action}'.`);
  }

  async function getStats({ domain = null } = {}) {
    const items = await list({ domain });
    return {
      backend: adapter.backend,
      total: items.length,
      pending: items.filter((i) => i.status === 'PENDING').length,
      synced: items.filter((i) => i.status === 'SYNCED').length,
      conflict: items.filter((i) => i.status === 'CONFLICT').length,
      failed: items.filter((i) => i.status === 'FAILED').length,
    };
  }

  async function clearSynced({ domain = null } = {}) {
    const items = await adapter.loadAll();
    const remaining = items.filter((i) => !(i.status === 'SYNCED' && (!domain || i.domain === domain)));
    await adapter.saveAll(remaining);
    return remaining.length;
  }

  return {
    backend: adapter.backend,
    enqueue,
    list,
    flush,
    resolveConflict,
    getStats,
    clearSynced,
  };
}

export const fieldCaptureQueue = createOfflineSyncQueue();
