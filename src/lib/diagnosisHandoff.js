'use client';

const STORAGE_KEY = 'carbonos.farmersAi.lastDiagnosis';
let memoryPayload = null;

export function saveDiagnosisHandoff(result, imageBlob) {
  memoryPayload = { result, imageBlob };
  try {
    if (typeof window !== 'undefined' && window.sessionStorage) {
      window.sessionStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          result,
          // Persist non-blob URLs safely; blob: URLs stay available in memoryPayload for client-side navigation
          imageBlob: typeof imageBlob === 'string' && !imageBlob.startsWith('blob:') ? imageBlob : null,
        })
      );
    }
  } catch {
    // Ignore storage quota errors
  }
}

export function readDiagnosisHandoff() {
  if (memoryPayload) return memoryPayload;
  try {
    if (typeof window !== 'undefined' && window.sessionStorage) {
      const raw = window.sessionStorage.getItem(STORAGE_KEY);
      if (raw) return JSON.parse(raw);
    }
  } catch {
    // Ignore parse/storage errors
  }
  return {};
}
