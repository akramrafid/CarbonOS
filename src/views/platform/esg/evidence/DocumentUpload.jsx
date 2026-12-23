'use client';

// Upload of any source document: what it is, then the file. The service checks, stores and queues it; reading happens
// in a process of its own, and the record shows the service's own state while that lasts.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgFetch, esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, Panel, Select, formValues, useAction } from '../ui';
import { BILL_TYPES, DOCUMENT_TYPES } from './evidenceModel';

export default function DocumentUpload({ facilities = [], replaces = null, onDone, onCancel, onGuided }) {
  const { t } = useTranslation();
  const D = (key, options) => t(`workspace.evidence.doc.${key}`, options);
  const action = useAction();
  const [type, setType] = useState(replaces?.document_type || 'electricity_bill');
  const submit = (e) => {
    e.preventDefault();
    const { file, ...fields } = formValues(e.currentTarget);
    action.run(async () => {
      const draft = await esgSend('POST', '/api/esg/evidence-documents', { ...fields, supersedes_id: replaces?.id });
      const body = new FormData();
      body.append('file', file);
      try {
        return await esgFetch(`/api/esg/evidence-documents/${draft.id}/file`, { method: 'POST', body });
      } catch (err) {
        await esgSend('POST', `/api/esg/evidence-documents/${draft.id}/archive`, {}).catch(() => {}); // no empty draft stays behind
        throw err;
      }
    }).then((sent) => sent && onDone(sent.id));
  };
  return (
    <Panel title={D(replaces ? 'newVersionTitle' : 'uploadTitle')} description={replaces ? D('newVersionBody', { name: replaces.filename }) : D('uploadBody')}
      actions={<Button onClick={onCancel}>{t('workspace.evidence.cancelEntry')}</Button>}>
      <Notice error={action.error} />
      <form onSubmit={submit} className="grid max-w-3xl gap-4 sm:grid-cols-2" aria-label={D('uploadTitle')} data-document-upload>
        <Select label={D('fact.type')} name="document_type" value={type} onChange={(e) => setType(e.target.value)} options={DOCUMENT_TYPES.map((id) => [id, t(`workspace.evidence.type.${id}`)])} />
        <Select label={t('workspace.evidence.facility')} name="facility_id" required={BILL_TYPES.includes(type)} defaultValue={replaces?.facility_id || ''}
          options={[['', D(BILL_TYPES.includes(type) ? 'chooseFacility' : 'wholeOrganisation')], ...facilities.map((f) => [f.id, f.name])]} />
        <Select label={D('fact.sensitivity')} name="sensitivity" defaultValue={replaces?.sensitivity || 'confidential'} options={['internal', 'confidential', 'restricted'].map((id) => [id, D(`sensitivities.${id}`)])} />
        <Input label={D('fact.sourceNote')} name="source_note" maxLength={500} hint={D('sourceHint')} />
        <div className="sm:col-span-2"><Input type="file" name="file" required accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.webp" label={D('fact.file')} hint={D('fileHint')} /></div>
        <div className="flex flex-wrap items-center gap-3 sm:col-span-2">
          <Button type="submit" variant="primary" loading={action.busy}>{D('send')}</Button>
          {!replaces && BILL_TYPES.includes(type) && <Button variant="link" onClick={onGuided}>{D('guided')}</Button>}
        </div>
      </form>
    </Panel>
  );
}
