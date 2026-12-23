// The audit trail: who did what and when. Entries are only ever added; the service can recheck the whole chain.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../components/ui/EvidenceDrawer';
import { esgGet } from '../../../lib/esgApi';
import { Button, Loading, Notice, Table, auditText, personName, useAction, useEsgData } from './ui';
import { formatMoment } from '../../../lib/format';

const PAGE = 50;

export default function AuditPanel() {
  const { t, i18n } = useTranslation();
  const A = (key, options) => t(`workspace.auditPage.${key}`, options);
  const [offset, setOffset] = useState(0);
  const [open, setOpen] = useState(null);
  const [check, setCheck] = useState(null);
  const events = useEsgData(`/api/esg/audit-events?limit=${PAGE}&offset=${offset}`);
  const action = useAction();
  const rows = events.data?.items || [];
  const total = events.data?.total ?? 0;
  const verify = () => action.run(async () => setCheck(await esgGet('/api/esg/audit-events/verify')));
  return (
    <section aria-label={A('title')} className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <p className="max-w-prose text-ui text-fg-secondary">{A('description')}</p>
        <Button onClick={verify} disabled={action.busy}>{A(action.busy ? 'checking' : 'check')}</Button>
      </div>
      {action.error && <Notice error={action.error} />}
      {check && (
        <div data-chain-valid={check.valid} className="space-y-1">
          <Notice error={check.valid ? null : A('broken')} message={check.valid ? A('intact', { count: check.chain.events_checked }) : null} />
          <p className="max-w-prose text-caption text-fg-secondary">{A('limitation')}</p>
        </div>
      )}
      <Loading tall state={events} empty={A('none')}>
        <Table caption={A('title')} rows={rows} columns={[
          { key: 'created_at', label: A('when'), render: (e) => <span className="whitespace-nowrap tabular-nums">{formatMoment(e.created_at, i18n.language)}</span> },
          { key: 'actor_sub', label: A('who'), render: (e) => personName(e.actor_sub, t) },
          { key: 'action', label: A('what'), render: (e) => <><span className="font-medium">{auditText(e.action, t)}</span><span lang="en" className="block font-mono text-caption text-fg-muted">{e.action}</span></> },
          { key: 'details', label: A('details'), hideLabel: true, align: 'right', render: (e) => <Button size="sm" variant="ghost" aria-label={A('showDetails', { seq: e.chain_seq ?? e.id })} onClick={() => setOpen(e)}>{A('details')}</Button> },
        ]} />
        <div className="flex flex-wrap items-center justify-between gap-3 text-caption text-fg-secondary">
          <p>{t('workspace.common.showing', { from: offset + 1, to: offset + rows.length, total })} {A('latest')}.</p>
          {total > PAGE && (
            <div className="flex gap-2">
              <Button size="sm" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>{t('workspace.common.previous')}</Button>
              <Button size="sm" disabled={offset + rows.length >= total} onClick={() => setOffset(offset + PAGE)}>{t('workspace.common.next')}</Button>
            </div>
          )}
        </div>
      </Loading>
      {open && (
        <EvidenceDrawer onClose={() => setOpen(null)} title={auditText(open.action, t)} subtitle={A('entry', { seq: open.chain_seq ?? open.id })}>
          <div className="space-y-5">
            <FactList>
              <Fact label={A('when')}>{formatMoment(open.created_at, i18n.language, 'second')}</Fact><Fact label={A('who')}>{personName(open.actor_sub, t)}</Fact>
              <Fact label={A('code')}><span lang="en" className="font-mono text-caption">{open.action}</span></Fact>
              <Fact label={A('record')}><span className="font-mono text-caption">{open.entity_id}</span></Fact>
              {open.event_hash && <Fact wide label={A('fingerprint')}><span className="break-all font-mono text-caption">{open.event_hash}</span></Fact>}
              {open.prev_hash && <Fact wide label={A('previous')}><span className="break-all font-mono text-caption">{open.prev_hash}</span></Fact>}
            </FactList>
            {open.data && <EvidenceSection title={A('details')}><pre lang="en" className="overflow-x-auto whitespace-pre-wrap break-all rounded-control bg-bg-elevated p-3 font-mono text-caption text-fg-primary">{JSON.stringify(open.data, null, 2)}</pre></EvidenceSection>}
          </div>
        </EvidenceDrawer>
      )}
    </section>
  );
}
