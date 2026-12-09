import React from 'react';
import PlanetGlobe from '../geo/PlanetGlobe';
import AtlasMap from '../geo/AtlasMap';
import HomeHero from './HomeHero';
import AccountabilityGap from './AccountabilityGap';
import BillToCarbonDemo from './BillToCarbonDemo';
import PlatformPillars from './PlatformPillars';
import AtlasPreview from './AtlasPreview';
import ProductTour from './ProductTour';
import IndustryStrip from './IndustryStrip';
import SectorReferenceProfiles from './SectorReferenceProfiles';
import MethodologySection from './MethodologySection';
import ConversionBand from './ConversionBand';
import '../marketing.css';

/**
 * Phase 02 flagship homepage (server component). Heavy SVG geometry is rendered here on the server and passed into the
 * client sections as elements, so it is delivered as HTML and never bundled into client JavaScript.
 */
export default function FlagshipHome() {
  return (
    <div data-page="flagship-home" className="w-full">
      <HomeHero globe={<PlanetGlobe className="h-auto w-full" />} />
      <AccountabilityGap />
      <BillToCarbonDemo />
      <PlatformPillars />
      <AtlasPreview map={<AtlasMap />} />
      <ProductTour />
      <IndustryStrip />
      <SectorReferenceProfiles />
      <MethodologySection />
      <ConversionBand />
    </div>
  );
}
