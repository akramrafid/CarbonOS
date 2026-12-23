'use client';

// One waiting item and the second person who decides about it. The service enforces that the author cannot decide.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button, Input, StatusBadge, personName } from '../ui';

export default function Decision({ row, author, allowed, me, busy, onDecide }) {
  const { t } = useTranslation();
  const B = (key, options) => t(`workspace.baseYear.${key}`, options);
  const [comment, setComment] = useState('');
  return (
    <div className="min-w-[12rem] space-y-2">
      <StatusBadge status={row.status} />
      <p className="text-xs text-fg-secondary">{t('workspace.ledgerPage.enteredBy')}: {personName(author, t)}{row.reviewed_by ? ` · ${t('workspace.ledgerPage.approvedBy')}: ${personName(row.reviewed_by, t)}` : ''}</p>
      {row.review_comment && <p className="text-xs text-fg-secondary">{B('comment')}: {row.review_comment}</p>}
      {row.status === 'PENDING' && allowed && (author === me ? <p className="text-xs text-fg-secondary">{B('other')}</p> : (
        <div className="space-y-2">
          <Input label={B('comment')} hint={B('commentNeeded')} value={comment} maxLength={2000} onChange={(e) => setComment(e.target.value)} />
          <div className="flex gap-2">
            <Button size="sm" disabled={busy} onClick={() => onDecide('approve', comment)}>{B('approve')}</Button>
            <Button size="sm" variant="secondary" disabled={busy || !comment.trim()} onClick={() => onDecide('reject', comment)}>{B('reject')}</Button>
          </div>
        </div>
      ))}
    </div>
  );
}
