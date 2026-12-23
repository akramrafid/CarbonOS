'use client';

// Which months have data, per facility and source, as the server reports it. A missing month says so in words: it is
// never drawn as zero, and colour is never the only signal.
import { Fragment } from 'react';
import { useTranslation } from 'react-i18next';
import { Loading, Panel, useEsgData } from '../ui';

const CELL = {
  approved: ['✓', 'text-status-success'], pending: ['…', 'text-status-warning'], partial: ['◐', 'text-status-warning'],
  rejected: ['✕', 'text-status-danger'], missing: ['!', 'font-bold text-status-danger'], not_due: ['–', 'text-fg-muted'],
};

export default function CoverageTable({ periodId, facilities, facilityId }) {
  const { t, i18n } = useTranslation();
  const coverage = useEsgData(periodId ? `/api/esg/periods/${periodId}/coverage` : null);
  const name = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const series = (coverage.data?.series || []).filter((s) => !facilityId || s.facility_id === facilityId);
  const months = series[0]?.months.map((m) => m.month) || [];
  const gaps = series.reduce((n, s) => n + s.months.filter((m) => ['missing', 'partial', 'rejected'].includes(m.status)).length, 0);
  const monthName = (month, style) => new Intl.DateTimeFormat(i18n.language === 'bn' ? 'bn-BD-u-nu-latn' : 'en-GB', { month: style, year: style === 'long' ? 'numeric' : undefined, timeZone: 'UTC' }).format(new Date(`${month}-01T00:00:00Z`));
  const groups = [...new Set(series.map((s) => s.facility_id))];

  return (
    <Panel title={t('workspace.coverage.title')} description={t('workspace.coverage.description')}>
      {(coverage.error || !coverage.data) && <Loading state={coverage} tall />}
      {coverage.data && series.length === 0 && <p className="text-ui text-fg-secondary">{t('workspace.ledgerPage.none')}</p>}
      {series.length > 0 && (
        <div className="space-y-3">
          <p className="text-ui font-medium text-fg-primary" data-coverage-gaps={gaps}>{gaps ? t('workspace.coverage.missingCount', { count: gaps }) : t('workspace.coverage.complete')}</p>
          <div className="overflow-x-auto rounded-surface border border-border-subtle bg-bg-surface" role="region" tabIndex={0} aria-label={t('workspace.coverage.scroll')}>
            <table className="w-full min-w-[680px] text-ui">
              <caption className="sr-only">{t('workspace.coverage.title')}</caption>
              <thead className="text-caption text-fg-secondary">
                <tr>
                  <th scope="col" className="sticky left-0 bg-bg-surface px-3 py-2 text-left font-medium">{t('workspace.coverage.source')}</th>
                  {months.map((m) => <th key={m} scope="col" className="px-1 py-2 text-center font-medium"><abbr title={monthName(m, 'long')} className="no-underline">{monthName(m, 'short')}</abbr></th>)}
                </tr>
              </thead>
              <tbody>
                {groups.map((facility) => (
                  <Fragment key={facility}>
                    <tr className="border-t border-border-subtle bg-bg-elevated"><th scope="rowgroup" colSpan={months.length + 1} className="px-3 py-1.5 text-left font-semibold text-fg-primary"><span className="sticky left-3">{name[facility] || facility}</span></th></tr>
                    {series.filter((s) => s.facility_id === facility).map((s) => (
                      <tr key={s.activity_type} className="border-t border-border-subtle" data-coverage-row={s.activity_type}>
                        <th scope="row" className="sticky left-0 whitespace-nowrap bg-bg-surface px-3 py-2 text-left font-medium text-fg-primary">{t(`workspace.activity.${s.activity_type}`)}</th>
                        {s.months.map((m) => (
                          <td key={m.month} className={`px-1 py-2 text-center ${m.status === 'missing' ? 'bg-status-danger/10' : ''}`} data-coverage={m.status} data-month={m.month}>
                            <span aria-hidden="true" className={CELL[m.status][1]}>{CELL[m.status][0]}</span>
                            <span className="sr-only">{t(`workspace.coverage.${m.status}`)}</span>
                          </td>
                        ))}
                      </tr>
                    ))}
                  </Fragment>
                ))}
              </tbody>
            </table>
          </div>
          <ul className="flex flex-wrap gap-x-5 gap-y-1 text-caption text-fg-secondary">
            {Object.entries(CELL).map(([id, [mark, cls]]) => <li key={id}><span aria-hidden="true" className={`mr-1.5 ${cls}`}>{mark}</span>{t(`workspace.coverage.${id}`)}</li>)}
          </ul>
        </div>
      )}
    </Panel>
  );
}
