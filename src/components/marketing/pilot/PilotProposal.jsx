'use client';

import React from 'react';
import { useTranslation } from 'react-i18next';
import { FACT_SOURCES, PILOT_PROPOSAL } from '../../../content/marketing/pilotProposal';
import { PublicLinks, PublicSection, PublicShell } from '../PublicPage';

const CHIP = 'inline-flex w-fit items-center rounded border border-status-warning/40 px-2 py-0.5 text-caption font-semibold text-status-warning';
const DOT = { done: 'border-accent bg-accent', waiting: 'border-status-warning bg-transparent', open: 'border-border-strong bg-transparent' };

/** /bangladesh-pilot: the challenge, an example project file and the pilot proposal. Nothing here is live data. */
export default function PilotProposal() {
  const { i18n } = useTranslation();
  const { proposal, title, intro, challenge, project, plan, needs, gives, links } = PILOT_PROPOSAL[i18n.language?.startsWith('bn') ? 'bn' : 'en'];
  return (
    <PublicShell title={title} intro={intro}>
      <p data-proposal className={`${CHIP} mt-4`}>{proposal}</p>

      <PublicSection id="challenge" title={challenge.title}>
        <dl className="mt-4 grid gap-6 sm:grid-cols-3">
          {challenge.facts.map(([figure, text, source], i) => (
            <div key={figure} className="border-t-2 border-accent pt-3">
              <dt className="text-3xl font-bold leading-tight tabular-nums text-fg-primary">{figure}</dt>
              <dd className="mt-2 text-base leading-relaxed text-fg-secondary">{text}
                <a href={FACT_SOURCES[i]} target="_blank" rel="noreferrer" className="mt-2 block text-ui text-fg-secondary underline underline-offset-4 hover:text-fg-primary focus-ring-standard">{challenge.source}: {source}</a>
              </dd>
            </div>
          ))}
        </dl>
        <p className="mt-6 max-w-prose text-base leading-relaxed text-fg-primary">{challenge.gap}</p>
        <p className="mt-2 text-ui text-fg-secondary">{challenge.checked}</p>
      </PublicSection>

      <PublicSection id="project-file" title={project.title} body={project.body}>
        <div data-project-file className="mt-4 rounded-surface border border-border-subtle bg-bg-surface p-5">
          <p className={CHIP}>{project.fictional}</p>
          <dl className="mt-3 divide-y divide-border-subtle">
            {['name', 'status', 'amount', 'serial'].map((key) => (
              <div key={key} className="grid gap-x-6 gap-y-1 py-3 sm:grid-cols-[12rem_1fr]">
                <dt className="text-ui text-fg-secondary">{project[key][0]}</dt>
                <dd className={`text-base text-fg-primary ${key === 'status' ? 'font-bold' : ''}`} data-project-field={key}>{project[key][1]}</dd>
              </div>
            ))}
          </dl>
          <h3 className="mt-4 text-ui font-semibold text-fg-primary">{project.stagesTitle}</h3>
          <ol className="mt-3 space-y-3">
            {project.stages.map(([name, state, kind]) => (
              <li key={name} className="flex gap-3">
                <span aria-hidden="true" className={`mt-1.5 h-3 w-3 shrink-0 rounded-full border-2 ${DOT[kind]}`} />
                <span className="text-base text-fg-primary">{name}<span className="block text-ui text-fg-secondary">{state}</span></span>
              </li>
            ))}
          </ol>
        </div>
      </PublicSection>

      <PublicSection id="proposal" title={plan.title}>
        <ol className="mt-4 grid gap-4 md:grid-cols-4">
          {plan.steps.map(([name, text], i) => {
            const optional = i === plan.steps.length - 1;
            return (
              <li key={name} className={`relative rounded-surface border p-4 ${optional ? 'border-dashed border-border-strong' : 'border-border-subtle bg-bg-surface'}`}>
                <h3 className="font-semibold text-fg-primary">{name}</h3>
                <p className="mt-1 text-ui leading-relaxed text-fg-secondary">{text}</p>
                {optional && <p className={`${CHIP} mt-2`}>{plan.optional}</p>}
                {!optional && <span aria-hidden="true" className="absolute -bottom-4 left-1/2 z-10 -translate-x-1/2 text-fg-secondary md:-right-3 md:bottom-auto md:left-auto md:top-1/2 md:-translate-y-1/2 md:translate-x-0"><span className="md:hidden">↓</span><span className="hidden md:inline">→</span></span>}
              </li>
            );
          })}
        </ol>
      </PublicSection>

      <div className="grid gap-x-10 md:grid-cols-2">
        <PublicSection {...needs} />
        <PublicSection {...gives} />
      </div>
      <PublicLinks links={links} />
    </PublicShell>
  );
}
