// Who belongs to the organisation, with which role, and the invitations that are still open.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../components/ui/Dialog';
import { esgSend } from '../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, Table, formValues, personName, useAction, useEsgData } from './ui';
import { formatMoment } from '../../../lib/format';

const ROLES = ['data_contributor', 'facility_manager', 'sustainability_controller', 'auditor', 'external_reviewer', 'executive_viewer', 'supplier_collaborator', 'esg_admin', 'org_owner'];

export default function MembersPanel({ me }) {
  const { t, i18n } = useTranslation();
  const T = (key, options) => t(`workspace.teamPage.${key}`, options);
  const members = useEsgData('/api/esg/members');
  const invitations = useEsgData('/api/esg/invitations');
  const action = useAction();
  const [link, setLink] = useState(null);
  const [inviting, setInviting] = useState(false);
  const [removing, setRemoving] = useState(null);
  const roles = ROLES.map((role) => [role, t(`nav.roles.${role}`)]);
  const list = (state) => (Array.isArray(state.data) ? state.data : state.data?.items || []);

  const invite = async (e) => {
    e.preventDefault();
    const created = await action.run(() => esgSend('POST', '/api/esg/invitations', formValues(e.target)), T('done.invite'));
    if (!created) return;
    setLink(`${window.location.origin}/platform/esg?invite=${encodeURIComponent(created.token)}`);
    setInviting(false);
    invitations.reload();
  };
  const change = async (path, method, body, done) => {
    await action.run(() => esgSend(method, path, body), T(`done.${done}`));
    setRemoving(null);
    members.reload();
    invitations.reload();
  };

  return (
    <div className="space-y-8">
      {!inviting && (action.error || action.message) && <Notice error={action.error} message={action.message} />}
      <Panel title={T('members')} description={T('membersDescription')}>
        <Loading tall state={members} empty={T('noMembers')}>
          <Table caption={T('members')} rows={list(members)} columns={[
            { key: 'user_sub', label: T('user'), render: (m) => <span className="font-medium">{personName(m.user_sub, t)}{m.user_sub === me ? ` (${T('you')})` : ''}</span> },
            { key: 'role', label: T('role'), render: (m) => (
              <select aria-label={T('roleFor', { who: personName(m.user_sub, t) })} value={m.role} disabled={action.busy} onChange={(e) => change(`/api/esg/members/${m.id}`, 'PATCH', { role: e.target.value }, 'role')}
                className="min-h-[44px] rounded-control border border-border-strong bg-bg-surface px-2 text-ui text-fg-primary sm:min-h-[32px]">
                {roles.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>) },
            { key: 'remove', label: T('remove'), hideLabel: true, align: 'right', render: (m) => <Button size="sm" variant="ghost" aria-label={`${T('remove')}: ${personName(m.user_sub, t)}`} onClick={() => setRemoving(m)}>{T('remove')}</Button> },
          ]} />
        </Loading>
      </Panel>
      <Panel title={T('invitations')} description={T('invitationsDescription')} actions={<Button variant="primary" onClick={() => setInviting(true)}>{T('invite')}</Button>}>
        {link && <div role="status" className="space-y-1 border-l-2 border-status-warning bg-status-warning/10 px-3 py-2 text-ui"><p className="font-medium text-fg-primary">{T('link')}</p><p className="break-all font-mono text-caption text-fg-primary">{link}</p></div>}
        <Loading state={invitations} empty={T('noInvitations')}>
          <Table caption={T('invitations')} rows={list(invitations)} columns={[
            { key: 'email', label: T('email') }, { key: 'role', label: T('role'), render: (i) => t(`nav.roles.${i.role}`, i.role) },
            { key: 'expires_at', label: T('expires'), render: (i) => formatMoment(i.expires_at, i18n.language, 'day') },
            { key: 'state', label: T('state'), render: (i) => T(i.accepted_at ? 'accepted' : i.revoked_at ? 'revoked' : 'pending') },
            { key: 'revoke', label: T('revoke'), hideLabel: true, align: 'right', render: (i) => (!i.accepted_at && !i.revoked_at
              ? <Button size="sm" variant="ghost" aria-label={`${T('revoke')}: ${i.email}`} disabled={action.busy} onClick={() => change(`/api/esg/invitations/${i.id}`, 'DELETE', undefined, 'revoke')}>{T('revoke')}</Button> : null) },
          ]} />
        </Loading>
      </Panel>
      {inviting && (
        <Dialog onClose={() => setInviting(false)} title={T('invite')}>
          <form onSubmit={invite} className="space-y-4" aria-label={T('invite')}>
            <Input label={T('email')} name="email" type="email" required maxLength={320} />
            <Select label={T('role')} name="role" options={roles} />
            <Notice error={action.error} />
            <Button type="submit" disabled={action.busy}>{T('create')}</Button>
          </form>
        </Dialog>
      )}
      {removing && (
        <Dialog onClose={() => setRemoving(null)} title={T('removeTitle', { who: personName(removing.user_sub, t) })} footer={<>
          <Button variant="ghost" onClick={() => setRemoving(null)}>{t('workspace.common.cancel')}</Button>
          <Button variant="destructive" disabled={action.busy} onClick={() => change(`/api/esg/members/${removing.id}`, 'DELETE', undefined, 'remove')}>{T('remove')}</Button></>}>
          <p className="text-ui text-fg-primary">{T('removeBody')}</p>
        </Dialog>
      )}
    </div>
  );
}
