// Field records that wait on this device, with their photos, in the browser's own database. Each belongs to one person in one
// organization; another person on the same device does not see it. A draft leaves only when the service has confirmed it.
import { esgFetch, esgSend } from '../../../../lib/esgApi';
import { GEO } from './texts';

const open = () => new Promise((resolve, reject) => {
  const request = indexedDB.open('carbonos-field', 1);
  request.onupgradeneeded = () => request.result.createObjectStore('drafts', { keyPath: 'key' });
  request.onsuccess = () => resolve(request.result);
  request.onerror = () => reject(request.error);
});
async function store(mode, work) {
  const db = await open();
  try {
    return await new Promise((resolve, reject) => {
      const transaction = db.transaction('drafts', mode);
      const request = work(transaction.objectStore('drafts'));
      transaction.oncomplete = () => resolve(request.result);
      transaction.onerror = transaction.onabort = () => reject(transaction.error);
    });
  } finally { db.close(); }
}

export const keepDraft = (draft) => store('readwrite', (s) => s.put(draft));
export const dropDraft = (key) => store('readwrite', (s) => s.delete(key));
export const listDrafts = async (owner) => (await store('readonly', (s) => s.getAll())).filter((d) => d.owner === owner).sort((a, b) => a.savedAt - b.savedAt);

/** The picture drawn again, at most 2000 pixels wide or high: position, device and other hidden data stay behind. */
export async function cleanPhoto(file) {
  const url = URL.createObjectURL(file);
  try {
    const image = new Image(); // not createImageBitmap: some versions of Safari refuse its option for turned photos, and an image element turns them by itself
    image.src = url;
    await image.decode();
    const scale = Math.min(1, 2000 / Math.max(image.naturalWidth, image.naturalHeight));
    const canvas = Object.assign(document.createElement('canvas'), { width: Math.round(image.naturalWidth * scale), height: Math.round(image.naturalHeight * scale) });
    canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise((resolve) => { canvas.toBlob(resolve, 'image/jpeg', 0.85); });
    return await blob.arrayBuffer(); // bytes, because Safari does not keep a Blob in the browser's database in a private window
  } finally { URL.revokeObjectURL(url); }
}

async function sendPhoto(photo, draft) {
  const document = await esgSend('POST', '/api/esg/evidence-documents', { document_type: 'other', sensitivity: 'restricted', source_note: `Field photo, ${draft.record.observed_on}`, period_start: draft.record.observed_on, period_end: draft.record.observed_on });
  const body = new FormData();
  body.append('file', new File([photo], `field-${draft.record.observed_on}.jpg`, { type: 'image/jpeg' }));
  try {
    await esgFetch(`/api/esg/evidence-documents/${document.id}/file`, { method: 'POST', body });
    return document.id;
  } catch (error) {
    await esgSend('POST', `/api/esg/evidence-documents/${document.id}/archive`, {}).catch(() => {});
    // The answer to an earlier attempt was lost: the photo is already there.
    const known = error.code === 'DUPLICATE_FILE' && error.message.match(/[0-9a-f]{8}-[0-9a-f-]{27}/)?.[0];
    if (known) return known;
    throw error;
  }
}

/** Photos first, then the record. After each photo the draft remembers it, so an interruption never sends one twice. */
export async function sendDraft(draft) {
  let now = draft;
  while (now.photos.length) {
    const id = await sendPhoto(now.photos[0], now);
    now = { ...now, photos: now.photos.slice(1), record: { ...now.record, documents: [...now.record.documents, id] } };
    await keepDraft(now).catch(() => {});
  }
  const saved = await esgSend('POST', `${GEO}/sites/${now.site}/field`, { client_key: now.key, record: now.record });
  await dropDraft(now.key).catch(() => {});
  return saved;
}
