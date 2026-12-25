'use client';

// One page of a stored original, rendered by the server to a fresh PNG (see inference/esg_rag/document_preview.py).
// The uploaded bytes themselves are never rendered in this origin: an <iframe> of a blob: URL would run with the
// application's origin, and the document route's CSP / attachment headers do not carry over to a blob.
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgDownloadBlob, esgSaveDownload } from '../../../../lib/esgApi';
import { Button, errorText } from '../ui';

/** `file`: the address of the original, e.g. /api/esg/bills/<id>/document. */
export function usePagePreview(file, page, version = 0) {
  const key = `${file}:${page}:${version}`;
  const [state, setState] = useState({ key: null });
  useEffect(() => {
    const controller = new AbortController();
    let url = null;
    esgDownloadBlob(`${file}/pages/${page}`, { signal: controller.signal }).then(
      async ({ blob, headers }) => {
        if (controller.signal.aborted) return;
        const width = Number(headers?.get('X-Coord-Width'));
        const height = Number(headers?.get('X-Coord-Height'));
        // Only the server's own rendering is drawn; anything else (an offline fixture, a proxy page) fails closed.
        if (blob.type !== 'image/png' || !(width > 0) || !(height > 0)) {
          setState({ key, status: 'unavailable' });
          return;
        }
        url = URL.createObjectURL(blob);
        const image = new Image();
        image.src = url;
        await image.decode().catch(() => {}); // until the image can be drawn the page says it is loading, not a blank sheet
        if (controller.signal.aborted) return;
        setState({ key, status: 'ready', url, width, height, pageCount: Math.max(1, Number(headers.get('X-Page-Count')) || 1) });
      },
      (err) => {
        if (controller.signal.aborted) return;
        if (err?.status === 404) setState({ key, status: 'not-retained' });
        else if (err?.status === 422) setState({ key, status: 'unavailable' });
        else setState({ key, status: 'error', message: errorText(err) });
      },
    );
    return () => { controller.abort(); if (url) URL.revokeObjectURL(url); };
  }, [file, page, key]);
  return state.key === key ? state : { status: 'loading' }; // a new page shows loading, never the previous page
}

export function PreviewStatus({ preview }) {
  const { t } = useTranslation();
  const box = 'rounded-control border border-dashed border-border-subtle p-4 text-ui text-fg-secondary';
  if (preview.status === 'loading') return <p role="status" className="text-ui text-fg-secondary">{t('workspace.evidence.loadingDocument', 'Loading the original document…')}</p>;
  if (preview.status === 'not-retained') return <p className={box}>{t('workspace.evidence.notRetained', 'The original document is not retained for this record. The extracted values and their source regions are still listed.')}</p>;
  if (preview.status === 'unavailable') return <p className={box} data-preview-unavailable>{t('workspace.evidence.notPreviewable', 'This page cannot be shown here. Download the original file to view it in your own viewer. The extracted values and their source regions are still listed.')}</p>;
  if (preview.status === 'error') return <p role="alert" className="text-ui text-status-danger">{preview.message}</p>;
  return <p className="text-caption text-fg-secondary">{t('workspace.evidence.previewNote', 'Pages are shown as images rendered by CarbonOS; links and embedded content in the original are not active here.')}</p>;
}

export function DownloadOriginal({ file, filename }) {
  const { t } = useTranslation();
  const [state, setState] = useState({ busy: false, failed: false });
  const save = async () => {
    setState({ busy: true, failed: false });
    try {
      await esgSaveDownload(file, filename || 'document');
      setState({ busy: false, failed: false });
    } catch {
      setState({ busy: false, failed: true });
    }
  };
  return (
    <div className="space-y-1">
      <Button variant="secondary" size="sm" onClick={save} disabled={state.busy}>{t('workspace.evidence.download', 'Download original file')}</Button>
      <p className="text-caption text-fg-secondary">{t('workspace.evidence.downloadNote', 'Saved to your device and opened in your own viewer, outside CarbonOS.')}</p>
      {state.failed && <p role="alert" className="text-caption text-status-danger">{t('workspace.evidence.downloadFailed', 'The download failed. Try again.')}</p>}
    </div>
  );
}
