'use client';

import React from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { RETIRED_ROUTES } from '../../config/retiredRoutes';
import { getCapability } from '../../config/capabilities';
import { CapabilityStatus } from '../ui/CapabilityStatus';

const TEXT = {
  en: {
    title: 'This page has been taken down',
    body: 'It was a design prototype. The projects, people, readings and amounts it showed were invented, so it has been removed until there is a working feature behind it.',
    state: 'Where this stands today',
    workspace: 'Open the carbon ledger',
    projects: 'Open carbon projects',
    all: 'See what works and what does not',
  },
  bn: {
    title: 'এই পাতাটি সরিয়ে নেওয়া হয়েছে',
    body: 'এটি ছিল একটি নকশার নমুনা। এতে দেখানো প্রকল্প, মানুষ, রিডিং ও অঙ্ক বানানো ছিল। এর পেছনে কার্যকর কোনো ব্যবস্থা না হওয়া পর্যন্ত পাতাটি বন্ধ থাকবে।',
    state: 'এখন কী অবস্থায় আছে',
    workspace: 'কার্বন লেজার খুলুন',
    projects: 'কার্বন প্রকল্প খুলুন',
    all: 'কী কাজ করে আর কী করে না, দেখুন',
  },
};

// Since P10 a working section stands where these three prototypes stood. It registers and issues nothing.
const NOW_PROJECTS = ['external_assurance', 'carbon_registry_view', 'registry_submission'];

/** Shown at every address in config/retiredRoutes.js. Carries no figures. */
export default function PrototypeNotice({ path }) {
  const { i18n } = useTranslation();
  const text = TEXT[i18n.language?.startsWith('bn') ? 'bn' : 'en'];
  const capabilityId = RETIRED_ROUTES[path];
  const projects = NOW_PROJECTS.includes(capabilityId);
  return (
    <section data-prototype-notice className="mx-auto w-full max-w-2xl py-10 sm:py-16">
      <h1 tabIndex={-1} className="text-2xl font-bold tracking-tight text-fg-primary outline-none sm:text-3xl">{text.title}</h1>
      <p className="mt-4 text-base leading-relaxed text-fg-secondary">{text.body}</p>
      <h2 className="mt-8 text-ui font-semibold text-fg-primary">{text.state}: {getCapability(capabilityId, i18n.language).name}</h2>
      <CapabilityStatus id={capabilityId} withNote className="mt-2" />
      <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-3 text-ui font-semibold">
        <Link href={projects ? '/platform/esg?section=carbon-projects' : '/platform/esg'} className="inline-flex min-h-[44px] items-center rounded-control bg-accent px-4 text-fg-inverse focus-ring-standard">{projects ? text.projects : text.workspace}</Link>
        <Link href="/company/trust#capabilities" className="inline-flex min-h-[44px] items-center text-accent underline underline-offset-4 focus-ring-standard">{text.all}</Link>
      </div>
    </section>
  );
}
