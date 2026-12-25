'use client';

// Settings: who you are in this organisation, what your role allows, and your display preferences.
// It shows permissions; it cannot change them (members are managed by an admin under Team & Permissions,
// and the API enforces every permission regardless of what this page shows).
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { chooseLanguage } from '../../../i18n';
import { Button, Panel, Table, personName } from './ui';
import { ThemeToggle } from '../../../components/ui/ThemeToggle';
import { StatusChip } from '../../../components/ui/StatusChip';
import { Fact } from '../../../components/ui/EvidenceDrawer';
import { sectionHref } from '../../../config/workspaceSections';

const PERMISSIONS = ['read', 'operate', 'write', 'review', 'admin'];

export default function SettingsPanel({ me, org, permissions, facilities, isDemo, onSignOut }) {
  const { t, i18n } = useTranslation();
  const S = (key) => t(`workspace.settings.${key}`);
  const language = i18n.language?.startsWith('bn') ? 'bn' : 'en';

  return (
    <div className="grid gap-10 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <Panel title={S('accessTitle')} description={S('accessDescription')}>
        <dl className="grid gap-4 sm:grid-cols-3">
          <Fact label={S('signedInAs')}>{isDemo && me?.sub ? personName(me.sub, t) : me?.name || me?.email || me?.sub}</Fact>
          <Fact label={S('organization')}>{org.name}</Fact>
          <Fact label={S('role')}>{t(`nav.roles.${org.role}`)}</Fact>
          <Fact label={S('facilities')}>{permissions.includes('facility_only') ? facilities.map((f) => f.name).join(', ') || S('noFacility') : S('everyFacility')}</Fact>
        </dl>
        <Table caption={S('permissionsCaption')} rowKey="key" rows={PERMISSIONS.map((key) => ({ key, granted: permissions.includes(key) }))} columns={[
          { key: 'permission', label: S('permission'), render: (r) => <span className="font-semibold">{S(`perm.${r.key}`)}</span> },
          { key: 'allows', label: S('allows'), render: (r) => S(`permDetail.${r.key}`) },
          { key: 'yours', label: S('yours'), render: (r) => <StatusChip tone={r.granted ? 'success' : 'neutral'}>{S(r.granted ? 'granted' : 'notGranted')}</StatusChip> },
        ]} />
        {permissions.includes('admin') && (
          <Link href={sectionHref('team')} className="inline-flex min-h-[44px] items-center text-ui font-semibold text-accent underline underline-offset-2">
            {S('manageTeam')}
          </Link>
        )}
      </Panel>

      <div className="space-y-8">
        <Panel title={S('preferencesTitle')} description={S('preferencesDescription')}>
          <div className="space-y-4">
            <div role="group" aria-label={S('language')} className="space-y-2">
              <p className="text-caption text-fg-secondary">{S('language')}</p>
              <div className="flex gap-2">
                {[['en', 'English'], ['bn', 'বাংলা']].map(([code, name]) => (
                  <Button
                    key={code}
                    lang={code}
                    variant={language === code ? 'secondary' : 'ghost'}
                    aria-pressed={language === code}
                    onClick={() => chooseLanguage(code)}
                  >
                    {name}
                  </Button>
                ))}
              </div>
            </div>
            <div className="space-y-2">
              <p className="text-caption text-fg-secondary">{S('theme')}</p>
              <ThemeToggle />
            </div>
          </div>
        </Panel>

        <Panel title={S('sessionTitle')}>
          <p className="text-ui text-fg-secondary">
            {isDemo
              ? S('sessionDemo')
              : S('sessionLive')}
          </p>
          <Button variant="secondary" onClick={onSignOut}>
            {S('signOut')}
          </Button>
        </Panel>
      </div>
    </div>
  );
}
