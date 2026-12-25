'use client';

// Organisational boundary by date, and the base year that depends on it.
import { useState } from 'react';
import RegulatoryExportsSection from './RegulatoryExportsSection';
import BaseYearPanel from './boundaries/BaseYearPanel';
import OwnershipPanel from './boundaries/OwnershipPanel';

export default function ComplianceAndBoundariesPanel({ can, me, periods, facilities }) {
  const [refresh, setRefresh] = useState(0); // an ownership change can make the base year uncertain
  return (
    <div className="space-y-6">
      <OwnershipPanel can={can} facilities={facilities} onChanged={() => setRefresh((n) => n + 1)} />
      <BaseYearPanel can={can} me={me} periods={periods} facilities={facilities} refresh={refresh} />
      <RegulatoryExportsSection />
    </div>
  );
}
