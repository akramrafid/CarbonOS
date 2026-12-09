'use client';

import React, { useEffect, useRef } from 'react';
import gsap from 'gsap';
import {
  ShieldCheck,
  CheckCircle2,
  ArrowRight,
  Terminal,
  Lock,
  Globe
} from '@/components/ui/icons';
import { useTranslation } from 'react-i18next';
import Link from 'next/link';
import { BangladeshSatelliteScanSvg } from './hero/BangladeshSatelliteScanSvg';
import { KpiTicker } from './ui/KpiTicker';
import { HeroPipelineCard } from './hero/HeroPipelineCard';

const Hero = () => {
  const containerRef = useRef(null);
  const telemetryTickRef = useRef(0);
  const { t } = useTranslation();

  useEffect(() => {
    const timer = setInterval(() => {
      if (typeof document !== 'undefined' && document.visibilityState === 'hidden') return;
      telemetryTickRef.current = (telemetryTickRef.current + 1) % 100;
    }, 4500);
    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const prefersReducedMotion = typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    let ctx = gsap.context(() => {
      if (prefersReducedMotion) {
        gsap.set(['.hero-bg', '.hero-watermark', '.hero-pill', '.hero-h1', '.hero-body', '.hero-cta', '.hero-terminal-card', '.hero-trust-badge'], {
          opacity: 1,
          scale: 1,
          x: 0,
          y: 0
        });
        return;
      }

      const tl = gsap.timeline();

      // Keep LCP elements (.hero-bg and .hero-h1) immediately visible (opacity: 1) on first paint
      tl.fromTo('.hero-bg',
        { scale: 1.03 },
        { scale: 1, duration: 0.72, ease: 'power2.out' },
        0
      );

      tl.fromTo('.hero-h1',
        { y: 12 },
        { y: 0, duration: 0.36, ease: 'power3.out', stagger: 0.04 },
        0
      );

      // Supporting chrome animates subtly without blocking LCP
      tl.fromTo(['.hero-pill', '.hero-body', '.hero-cta'],
        { y: 10, opacity: 0.85 },
        { y: 0, opacity: 1, duration: 0.36, ease: 'power3.out', stagger: 0.04 },
        0.06
      );

      const isMobile = typeof window !== 'undefined' && window.innerWidth < 768;

      tl.fromTo('.hero-terminal-card',
        { x: isMobile ? 0 : 14, y: isMobile ? 12 : 0, opacity: 0.9 },
        { x: 0, y: 0, opacity: 1, duration: 0.36, ease: 'power3.out' },
        0.08
      );

      tl.fromTo('.hero-trust-badge',
        { y: 8, opacity: 0.85 },
        { y: 0, opacity: 1, duration: 0.24, ease: 'power3.out', stagger: 0.04 },
        0.16
      );

    }, containerRef);

    return () => ctx.revert();
  }, []);

  return (
    <section
      ref={containerRef}
      className="relative min-h-[100dvh] w-full flex items-center justify-center overflow-hidden bg-bg-canvas"
    >
      {/* Background Photography with Modern Composite Layering */}
      <img
        src="/hero_landscape.webp"
        alt=""
        aria-hidden="true"
        width={1024}
        height={1024}
        fetchPriority="high"
        decoding="async"
        className="hero-bg absolute inset-0 z-0 w-full h-full object-cover"
      />

      {/* High-Contrast Theme-Aware Atmospheric Overlay */}
      <div className="absolute inset-0 z-0 bg-gradient-to-t from-bg-canvas via-bg-canvas/85 to-bg-canvas/75"></div>

      {/* Atmospheric Watermark */}
      <div className="hero-watermark absolute top-[12%] left-0 w-full text-center z-0 pointer-events-none select-none overflow-hidden">
        <span className="font-display font-extrabold text-[12vw] leading-none text-fg-primary/[0.04] tracking-[-0.05em] uppercase whitespace-nowrap">
          CARBONOS
        </span>
      </div>

      <div className="relative z-10 container mx-auto px-3 sm:px-6 lg:px-12 pt-10 sm:pt-14 pb-16 w-full flex flex-col justify-between min-h-[100dvh] min-w-0">

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-8 items-center my-auto min-w-0">

          {/* Left Column: Brand Statement & Primary Actions */}
          <div className="lg:col-span-7 flex flex-col items-start text-left pt-4 lg:pt-0 min-w-0">

            {/* Product Method Status Pill */}
            <div className="hero-pill inline-flex flex-wrap items-center gap-2 sm:gap-2.5 bg-bg-surface/90 backdrop-blur-md border border-border-strong rounded-full py-1.5 px-3 sm:px-4 mb-6 max-w-full shadow-sm transition-colors duration-200">
              <span className="font-mono text-[11px] font-semibold tracking-wider text-accent uppercase">
                CarbonOS 3.0
              </span>
              <span className="text-border-strong" aria-hidden="true">|</span>
              <span className="font-sans text-[11px] text-fg-secondary hidden sm:inline">
                GHG Protocol Scope 1 &amp; 2 method
              </span>
              <span className="bg-bg-muted text-accent border border-accent/30 font-mono text-[10px] px-1.5 py-0.5 rounded font-bold">
                SANDBOX PROTOTYPE
              </span>
            </div>

            {/* Headline with High-Impact Contrast & Fluid Responsiveness */}
            <h1 className="flex flex-col mb-6 w-full tracking-tight min-w-0">
              <span className="hero-h1 font-display font-extrabold text-3xl sm:text-5xl lg:text-[64px] leading-[1.08] text-fg-primary">
                Bangladesh&apos;s
              </span>
              <span className="hero-h1 font-display font-extrabold text-3xl sm:text-5xl lg:text-[64px] leading-[1.08] text-fg-primary">
                Carbon Infrastructure
              </span>
              <span className="hero-h1 font-display font-extrabold text-3xl sm:text-5xl lg:text-[68px] leading-[1.08] text-accent mt-1">
                &amp; Climate Intelligence.
              </span>
            </h1>

            {/* Precision Subtitle */}
            <p className="hero-body font-sans text-base sm:text-lg lg:text-xl text-fg-secondary max-w-[620px] leading-relaxed mb-8 font-normal min-w-0">
              Deterministic corporate GHG accounting, evidence-linked digital MRV workflows, and climate risk modeling built for Bangladesh&apos;s industrial and agricultural sectors.
            </p>

            {/* Action Buttons & Fast Proof */}
            <div className="hero-cta flex flex-wrap gap-4 items-center mb-10 w-full min-w-0">
              <Link
                href="/platform/marketplace"
                className="group relative inline-flex items-center justify-center bg-accent hover:bg-accent-hover text-fg-inverse font-sans font-bold text-sm sm:text-base px-7 py-4 rounded-full transition-colors duration-200 shadow-sm min-h-[48px] focus-ring-standard"
              >
                <span>Explore Credit Listings</span>
                <ArrowRight size={18} className="ml-2 group-hover:translate-x-1 transition-transform" aria-hidden="true" />
              </Link>

              <Link
                href="/platform/carbon-registry"
                className="inline-flex items-center justify-center bg-bg-surface/90 hover:bg-bg-elevated text-fg-primary border border-border-strong font-sans font-medium text-sm sm:text-base px-6 py-4 rounded-full backdrop-blur-md transition-colors duration-200 min-h-[48px] focus-ring-standard"
              >
                <Terminal size={16} className="mr-2 text-accent" aria-hidden="true" />
                <span>Registry Terminal</span>
              </Link>

              <Link
                href="/platform/saas-dashboard"
                className="inline-flex items-center text-xs font-mono text-fg-secondary hover:text-accent px-2 py-2 min-h-[44px] transition-colors focus-ring-standard rounded-lg"
              >
                <Lock size={12} className="mr-1.5 text-accent" aria-hidden="true" />
                <span>Enterprise ESG Portal →</span>
              </Link>
            </div>

            {/* Regulatory Alignment Micro-Badges */}
            <div className="flex flex-wrap gap-6 pt-6 border-t border-border-subtle w-full min-w-0">
              <div className="hero-trust-badge flex items-center space-x-2 text-xs text-fg-secondary">
                <CheckCircle2 size={16} className="text-accent shrink-0" aria-hidden="true" />
                <span>Cited, second-person-approved factors only</span>
              </div>
              <div className="hero-trust-badge flex items-center space-x-2 text-xs text-fg-secondary">
                <ShieldCheck size={16} className="text-accent shrink-0" aria-hidden="true" />
                <span>Every ledger line traceable to its evidence</span>
              </div>
              <div className="hero-trust-badge flex items-center space-x-2 text-xs text-fg-secondary">
                <Globe size={16} className="text-accent shrink-0" aria-hidden="true" />
                <span>Labelled NOT ASSURED until a verifier signs</span>
              </div>
            </div>

          </div>

          {/* Right Column: Corporate SaaS Pipeline replacing the dashboard */}
          <div className="lg:col-span-5 w-full min-w-0">
            <HeroPipelineCard />
          </div>

        </div>

      </div>

      {/* Sentinel for Navbar */}
      <div id="hero-sentinel" className="absolute bottom-0 w-full h-1"></div>
    </section>
  );
};

export default Hero;

