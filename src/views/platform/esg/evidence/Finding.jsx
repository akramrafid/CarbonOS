import { useTranslation } from 'react-i18next';

/** One finding in the reader's language. The service's own sentence (English) follows when it names values. */
export function Finding({ finding }) {
  const { t, i18n } = useTranslation();
  const key = `workspace.evidence.finding.${finding.code}`;
  const known = i18n.exists(key);
  return (
    <li data-finding={finding.code} className={`border-l-2 pl-3 text-ui ${finding.blocking ? 'border-status-danger' : 'border-status-warning'}`}>
      <p className="text-fg-primary">
        <span className="font-medium">{t(finding.blocking ? 'workspace.evidence.doc.mustSolve' : 'workspace.evidence.doc.toKnow')}: </span>
        {known ? t(key) : <span lang="en">{finding.detail || finding.code}</span>}
      </p>
      {known && finding.detail && <p lang="en" className="break-words text-caption text-fg-muted">{finding.detail}</p>}
    </li>
  );
}
