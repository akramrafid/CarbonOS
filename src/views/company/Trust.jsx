'use client';

import React from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { PageHeader } from '../../components/ui/PageHeader';
import { CapabilityStatus } from '../../components/ui/CapabilityStatus';
import { CAPABILITIES, CAPABILITY_STATUSES, getCapability } from '../../config/capabilities';

const TEXT = {
  en: {
    title: 'What works, and what does not',
    intro: 'CarbonOS is a working prototype. This page lists every capability with its real status, including the ones we withdrew because their results were wrong.',
    capabilities: 'Capabilities',
    groups: { ledger: 'Carbon accounting', assurance: 'Assurance and exports', nature: 'Forests, biochar and solar', farm: 'Farming', market: 'Credits and payments', connections: 'Outside connections' },
    statusTitle: 'What each status means',
    controlsTitle: 'Controls in the ledger',
    controls: [
      ['Organisation boundaries', 'What you can see comes from your membership record on the server. A role or organisation written in a sign-in token is ignored.'],
      ['Two people', 'The person who submits a record cannot approve it. The person who prepares a calculation cannot lock it.'],
      ['Reproducible figures', 'Exact decimals, approved factors and the formula for each line. Missing data is listed, never filled in.'],
      ['History that cannot be edited', 'The database refuses changes to locked reports and the audit trail. A hash chain shows if someone bypassed it. A hash is not an audit opinion.'],
      ['Limited AI', 'Text recognition and the Copilot only suggest. They cannot approve, calculate or change a record.'],
    ],
    dataTitle: 'Where your documents go',
    data: [
      'Files are stored by the ESG service under your organisation.',
      'Reading and searching run on that service. If an outside AI model is switched on, the relevant text is sent to that provider.',
      'Hosting location, retention, deletion and provider terms are not agreed yet. They must be before real company data is used.',
    ],
    links: ['How data is used', 'Service status and terms', 'How it works'],
  },
  bn: {
    title: 'কী কাজ করে, আর কী করে না',
    intro: 'CarbonOS একটি কার্যকর প্রোটোটাইপ। এই পাতায় প্রতিটি সক্ষমতার আসল অবস্থা আছে। ফল ভুল হতো বলে যেগুলো আমরা প্রত্যাহার করেছি, সেগুলোও আছে।',
    capabilities: 'সক্ষমতা',
    groups: { ledger: 'কার্বন হিসাব', assurance: 'নিশ্চয়তা ও রপ্তানি ফাইল', nature: 'বন, বায়োচার ও সৌরবিদ্যুৎ', farm: 'কৃষি', market: 'ক্রেডিট ও অর্থপ্রদান', connections: 'বাইরের সংযোগ' },
    statusTitle: 'কোন অবস্থার মানে কী',
    controlsTitle: 'লেজারের নিয়ন্ত্রণ',
    controls: [
      ['প্রতিষ্ঠানের সীমানা', 'আপনি কী দেখতে পাবেন তা ঠিক হয় সার্ভারে থাকা সদস্যপদ থেকে। সাইন-ইন টোকেনে লেখা ভূমিকা বা প্রতিষ্ঠান মানা হয় না।'],
      ['দুজন মানুষ', 'যিনি রেকর্ড জমা দেন তিনি অনুমোদন দিতে পারেন না। যিনি হিসাব তৈরি করেন তিনি লক করতে পারেন না।'],
      ['পুনরুৎপাদনযোগ্য সংখ্যা', 'নির্ভুল দশমিক, অনুমোদিত ফ্যাক্টর ও প্রতিটি লাইনের সূত্র। তথ্য না থাকলে তা জানানো হয়, বসিয়ে দেওয়া হয় না।'],
      ['ইতিহাস বদলানো যায় না', 'লক করা প্রতিবেদন ও নিরীক্ষা রেকর্ড ডেটাবেস বদলাতে দেয় না। কেউ পাশ কাটালে হ্যাশ চেইন তা দেখায়। হ্যাশ কোনো নিরীক্ষা মতামত নয়।'],
      ['সীমিত এআই', 'লেখা শনাক্তকরণ ও কোপাইলট শুধু প্রস্তাব দেয়। এগুলো রেকর্ড অনুমোদন, গণনা বা বদল করতে পারে না।'],
    ],
    dataTitle: 'আপনার নথি কোথায় যায়',
    data: [
      'ফাইল ESG সেবায় আপনার প্রতিষ্ঠানের অধীনে সংরক্ষিত হয়।',
      'পড়া ও খোঁজা ওই সেবাতেই চলে। বাইরের এআই মডেল চালু থাকলে প্রাসঙ্গিক লেখা সেই প্রতিষ্ঠানের কাছে পাঠানো হয়।',
      'হোস্টিংয়ের স্থান, সংরক্ষণের মেয়াদ, মুছে ফেলা ও সেবাদাতার শর্ত এখনো ঠিক হয়নি। আসল কোম্পানির তথ্য ব্যবহারের আগে তা ঠিক করতে হবে।',
    ],
    links: ['তথ্য কীভাবে ব্যবহার হয়', 'সেবার অবস্থা ও শর্ত', 'কীভাবে কাজ করে'],
  },
};
const LINKS = ['/company/privacy', '/company/terms', '/how-it-works'];
const H2 = ({ children, ...props }) => <h2 {...props} className="mt-12 scroll-mt-24 text-xl font-bold text-fg-primary">{children}</h2>;

export default function Trust() {
  const { i18n } = useTranslation();
  const lang = i18n.language?.startsWith('bn') ? 'bn' : 'en';
  const text = TEXT[lang];
  return (
    <div className="mx-auto w-full max-w-4xl px-6 pb-16 pt-12 sm:pt-16 lg:px-12">
      <PageHeader title={text.title} description={text.intro} />

      <H2 id="capabilities">{text.capabilities}</H2>
      {Object.entries(text.groups).map(([group, label]) => (
        <section key={group} aria-label={label} className="mt-6">
          <h3 className="text-ui font-semibold text-fg-secondary">{label}</h3>
          <dl className="mt-2 divide-y divide-border-subtle border-y border-border-subtle">
            {CAPABILITIES.filter((c) => c.group === group).map((c) => {
              const { name, note } = getCapability(c.id, lang);
              return (
                <div key={c.id} className="grid gap-x-6 gap-y-1 py-3 sm:grid-cols-[14rem_1fr]">
                  <dt className="font-semibold text-fg-primary">{name}<span className="mt-1 block"><CapabilityStatus id={c.id} /></span></dt>
                  <dd className="text-base leading-relaxed text-fg-secondary">{note}</dd>
                </div>
              );
            })}
          </dl>
        </section>
      ))}

      <H2>{text.statusTitle}</H2>
      <dl className="mt-3 space-y-2 text-base leading-relaxed">
        {Object.entries(CAPABILITY_STATUSES).map(([key, s]) => (
          <div key={key}><dt className="inline font-semibold text-fg-primary">{s[lang]}: </dt><dd className="inline text-fg-secondary">{s[`meaning_${lang}`]}</dd></div>
        ))}
      </dl>

      <H2>{text.controlsTitle}</H2>
      <dl className="mt-3 divide-y divide-border-subtle border-y border-border-subtle">
        {text.controls.map(([title, body]) => (
          <div key={title} className="grid gap-x-6 gap-y-1 py-3 sm:grid-cols-[14rem_1fr]">
            <dt className="font-semibold text-fg-primary">{title}</dt>
            <dd className="text-base leading-relaxed text-fg-secondary">{body}</dd>
          </div>
        ))}
      </dl>

      <H2>{text.dataTitle}</H2>
      <ul className="mt-3 max-w-prose list-disc space-y-2 pl-5 text-base leading-relaxed text-fg-secondary">
        {text.data.map((line) => <li key={line}>{line}</li>)}
      </ul>
      <p className="mt-8 flex flex-wrap gap-x-6 text-ui font-semibold">
        {LINKS.map((href, i) => <Link key={href} href={href} className="inline-flex min-h-[44px] items-center text-accent underline underline-offset-4 focus-ring-standard">{text.links[i]}</Link>)}
      </p>
    </div>
  );
}
