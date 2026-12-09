'use client';

// Settings: who you are in this organisation, what your role allows, and your display preferences.
// It shows permissions; it cannot change them (members are managed by an admin under Team & Permissions,
// and the API enforces every permission regardless of what this page shows).
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { Button, Panel } from './ui';
import { ThemeToggle } from '../../../components/ui/ThemeToggle';
import { roleLabel } from '../../../components/layout/navParts';
import { sectionHref } from '../../../config/workspaceSections';

const PERMISSIONS = [
  ['read', 'View', 'See records, calculations, reports and disclosures for this organisation.'],
  ['write', 'Contribute', 'Create drafts, upload evidence and submit records for review.'],
  ['review', 'Review', 'Approve or reject records submitted by someone else, and read the audit trail. Nobody can approve their own record.'],
  ['admin', 'Administer', 'Manage members, roles and invitations, and the organisation setup.'],
];

export default function SettingsPanel({ me, org, permissions, isDemo, onSignOut }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language?.startsWith('bn') ? 'bn' : 'en';

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <Panel title={t('workspace.settings.accessTitle', 'Your access')} description={t('workspace.settings.accessDescription', 'Permissions come from your role in this organisation. Only an admin can change roles.')}>
        <dl className="grid gap-3 sm:grid-cols-3 text-sm">
          <div>
            <dt className="font-mono text-[11px] uppercase tracking-wider text-fg-muted">{t('workspace.settings.signedInAs', 'Signed in as')}</dt>
            <dd className="mt-1 text-fg-primary break-words">{me?.name || me?.email || me?.sub || '—'}</dd>
          </div>
          <div>
            <dt className="font-mono text-[11px] uppercase tracking-wider text-fg-muted">{t('workspace.settings.organization', 'Organisation')}</dt>
            <dd className="mt-1 text-fg-primary break-words">{org.name}</dd>
          </div>
          <div>
            <dt className="font-mono text-[11px] uppercase tracking-wider text-fg-muted">{t('workspace.settings.role', 'Role')}</dt>
            <dd className="mt-1 text-fg-primary">{t(`nav.roles.${org.role}`, roleLabel(org.role))}</dd>
          </div>
        </dl>
        <table className="w-full text-left text-sm">
          <caption className="sr-only">{t('workspace.settings.permissionsCaption', 'What your role allows')}</caption>
          <thead className="font-mono text-[11px] uppercase tracking-wider text-fg-secondary">
            <tr>
              <th scope="col" className="py-2 pr-3">{t('workspace.settings.permission', 'Permission')}</th>
              <th scope="col" className="py-2 pr-3">{t('workspace.settings.allows', 'Allows')}</th>
              <th scope="col" className="py-2">{t('workspace.settings.yours', 'Your role')}</th>
            </tr>
          </thead>
          <tbody>
            {PERMISSIONS.map(([key, label, detail]) => {
              const granted = permissions.includes(key);
              return (
                <tr key={key} className="border-t border-border-subtle align-top">
                  <th scope="row" className="py-2 pr-3 font-semibold text-fg-primary">{t(`workspace.settings.perm.${key}`, label)}</th>
                  <td className="py-2 pr-3 text-fg-secondary">{t(`workspace.settings.permDetail.${key}`, detail)}</td>
                  <td className="py-2 font-mono text-xs">
                    {granted
                      ? <span className="text-accent">{t('workspace.settings.granted', 'Granted')}</span>
                      : <span className="text-fg-muted">{t('workspace.settings.notGranted', 'Not granted')}</span>}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {permissions.includes('admin') && (
          <Link href={sectionHref('team')} className="inline-flex min-h-[44px] items-center text-sm font-semibold text-accent underline underline-offset-2 focus-ring-standard">
            {t('workspace.settings.manageTeam', 'Manage members and roles')}
          </Link>
        )}
      </Panel>

      <div className="space-y-6">
        <Panel title={t('workspace.settings.preferencesTitle', 'Preferences')} description={t('workspace.settings.preferencesDescription', 'Saved in this browser only.')}>
          <div className="space-y-4">
            <div role="group" aria-label={t('workspace.settings.language', 'Language')} className="space-y-2">
              <p className="font-mono text-[11px] uppercase tracking-wider text-fg-secondary">{t('workspace.settings.language', 'Language')}</p>
              <div className="flex gap-2">
                {[['en', 'English'], ['bn', 'বাংলা']].map(([code, name]) => (
                  <Button
                    key={code}
                    lang={code}
                    variant={language === code ? 'secondary' : 'ghost'}
                    aria-pressed={language === code}
                    onClick={() => i18n.changeLanguage(code)}
                  >
                    {name}
                  </Button>
                ))}
              </div>
            </div>
            <div className="space-y-2">
              <p className="font-mono text-[11px] uppercase tracking-wider text-fg-secondary">{t('workspace.settings.theme', 'Theme')}</p>
              <ThemeToggle variant="segmented" />
            </div>
          </div>
        </Panel>

        <Panel title={t('workspace.settings.sessionTitle', 'Session')}>
          <p className="text-sm text-fg-secondary">
            {isDemo
              ? t('workspace.settings.sessionDemo', 'This is a demonstration workspace with fictional data. Nothing here is an organisation’s real inventory.')
              : t('workspace.settings.sessionLive', 'You are working with this organisation’s records.')}
          </p>
          <Button variant="secondary" onClick={onSignOut}>
            {t('workspace.settings.signOut', 'Sign out')}
          </Button>
        </Panel>
      </div>
    </div>
  );
}
