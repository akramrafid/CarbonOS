'use client';

// EU exports: what was withdrawn and why. Neither control is offered; the ledger data behind them is unchanged.
import { useTranslation } from 'react-i18next';
import { getCapability } from '../../../config/capabilities';
import { CapabilityStatus } from '../../../components/ui/CapabilityStatus';
import { Panel } from './ui';

export default function RegulatoryExportsSection() {
  const { t, i18n } = useTranslation();
  return (
    <Panel title={t('workspace.withdrawnExports.title')} description={t('workspace.withdrawnExports.body')}>
      <dl className="space-y-4">
        {['cbam_export', 'deforestation_screening'].map((id) => (
          <div key={id}>
            <dt className="mb-1 text-sm font-semibold text-fg-primary">{getCapability(id, i18n.language).name}</dt>
            <dd><CapabilityStatus id={id} withNote /></dd>
          </div>
        ))}
      </dl>
    </Panel>
  );
}
