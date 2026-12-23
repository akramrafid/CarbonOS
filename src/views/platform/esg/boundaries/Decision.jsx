'use client';

// One waiting item and the second person who decides about it. The service enforces that the author cannot decide.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../../components/ui/Dialog';
import { Button, Input, StatusBadge, personName } from '../ui';

export default function Decision({ row, author, allowed, me, busy, onDecide }) {
  const { t } = useTranslation();
  const B = (key, options) => t(`workspace.baseYear.${key}`, options);
  const [rejecting, setRejecting] = useState(false);
  const [comment, setComment] = useState('');
  return (
    <div className="space-y-1.5">
      <StatusBadge status={row.status} />
      <p className="text-caption text-fg-secondary">{t('workspace.ledgerPage.enteredBy')}: {personName(author, t)}{row.reviewed_by ? ` · ${t('workspace.ledgerPage.approvedBy')}: ${personName(row.reviewed_by, t)}` : ''}</p>
      {row.review_comment && <p className="text-caption text-fg-secondary">{B('comment')}: {row.review_comment}</p>}
      {row.status === 'PENDING' && allowed && (author === me ? <p className="text-caption text-fg-secondary">{B('other')}</p> : (
        <div className="flex gap-2">
          <Button size="sm" disabled={busy} onClick={() => onDecide('approve', '')}>{B('approve')}</Button>
          <Button size="sm" variant="ghost" disabled={busy} onClick={() => setRejecting(true)}>{B('reject')}</Button>
        </div>
      ))}
      {rejecting && (
        <Dialog onClose={() => setRejecting(false)} title={B('reject')} subtitle={B('commentNeeded')}>
          <form className="space-y-4" onSubmit={async (e) => { e.preventDefault(); await onDecide('reject', comment); setRejecting(false); }}>
            <Input label={B('comment')} value={comment} required maxLength={2000} onChange={(e) => setComment(e.target.value)} />
            <Button type="submit" variant="destructive" disabled={busy || !comment.trim()}>{B('reject')}</Button>
          </form>
        </Dialog>
      )}
    </div>
  );
}
