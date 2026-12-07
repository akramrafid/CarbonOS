'use client';

import React from 'react';
import EditorialLanding from '../components/editorial/EditorialLanding';

/* [COMMENTED OUT FOR PERSONAL REFERENCE — previous multi-section landing replaced by ZERO editorial landing]
import Hero from '../components/Hero';
import TrustBar from '../components/TrustBar';
import ClientShowcase from '../components/ClientShowcase';
import LiveMetrics from '../components/LiveMetrics';
import PlatformModules from '../components/PlatformModules';
import CorporateSaaSPipeline from '../components/CorporateSaaSPipeline';
import Roadmap from '../components/Roadmap';
import SectorFocus from '../components/SectorFocus';
import Philosophy from '../components/Philosophy';
import FrameworkAlignment from '../components/FrameworkAlignment';
import Pricing from '../components/Pricing';
*/

function Home() {
  return (
    <>
      <EditorialLanding />
      {/* [COMMENTED OUT FOR PERSONAL REFERENCE — previous landing sections kept archived]
      <section id="hero"><Hero /></section>
      <TrustBar />
      <section id="clients"><ClientShowcase /></section>
      <LiveMetrics />
      <section id="platform"><PlatformModules /></section>
      <section id="saas-pipeline"><CorporateSaaSPipeline /></section>
      <section id="roadmap"><Roadmap /></section>
      <section id="sectors"><SectorFocus /></section>
      <section id="philosophy"><Philosophy /></section>
      <section id="framework"><FrameworkAlignment /></section>
      <section id="pricing"><Pricing /></section>
      */}
    </>
  );
}

export default Home;
