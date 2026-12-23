import React from 'react';
import { CAPABILITIES } from '../../../config/capabilities';
import PlanetGlobe from '../geo/PlanetGlobe';
import AtlasMap from '../geo/AtlasMap';
import HomeHero from './HomeHero';
import Challenge from './Challenge';
import EvidenceChain from './EvidenceChain';
import BillToCarbonDemo from './BillToCarbonDemo';
import Applications from './Applications';
import ProductTour from './ProductTour';
import WorkingStatus from './WorkingStatus';
import PilotBand from './PilotBand';
import '../marketing.css';

/**
 * The homepage: challenge, proposition, one bill followed to the ledger, where it applies, the product, what works, pilot.
 * The drawings and the capability list are rendered here on the server, so neither is part of the page's scripts.
 */
export default function FlagshipHome() {
  const capabilities = CAPABILITIES.map(({ id, status, name_en, name_bn }) => ({ id, status, en: name_en, bn: name_bn }));
  return (
    <div data-page="flagship-home" className="w-full">
      <HomeHero globe={<PlanetGlobe className="h-auto w-full" />} />
      <Challenge />
      <EvidenceChain />
      <BillToCarbonDemo />
      <Applications map={<AtlasMap />} />
      <ProductTour />
      <WorkingStatus capabilities={capabilities} />
      <PilotBand />
    </div>
  );
}
