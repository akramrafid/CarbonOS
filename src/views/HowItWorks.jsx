'use client';

import React from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { PageHeader } from '../components/ui/PageHeader';

const TEXT = {
  en: {
    title: 'How it works',
    intro: 'A factory’s utility bills become an emissions report that someone else can check. People approve; software only calculates.',
    steps: [
      ['Add the bill', 'Upload an electricity, gas or fuel bill, or type the figures. Text recognition suggests the values it can read.', 'You get: a stored document and suggested values.'],
      ['Check each value', 'Compare every value with the bill. Correct it if needed and submit it. Nothing reaches the ledger until a person confirms it.', 'You get: an activity record linked to its bill.'],
      ['A second person approves', 'The person who submitted a record cannot approve it. A reviewer approves it, or sends it back with a reason.', 'You get: an approved record with both names.'],
      ['Calculate', 'The server multiplies approved activity by approved emission factors, in exact decimals. Missing factors are listed, never guessed.', 'You get: Scope 1 and 2 totals, with the formula for each line.'],
      ['Lock and report', 'A different person locks the period. The locked report can be exported again later and stays the same. A later correction creates a new version.', 'You get: a report where every total leads back to its bills.'],
    ],
    notTitle: 'What it does not do',
    not: ['It does not issue, sell or verify carbon credits.', 'It is not connected to sensors, meters or any government registry.', 'It does not replace an accredited verifier. No auditor has reviewed the method yet.'],
    demo: 'Try it with a fictional company', limits: 'See what works and what does not',
  },
  bn: {
    title: 'কীভাবে কাজ করে',
    intro: 'কারখানার ইউটিলিটি বিল থেকে তৈরি হয় এমন একটি নিঃসরণ প্রতিবেদন, যা অন্য কেউ মিলিয়ে দেখতে পারেন। অনুমোদন দেন মানুষ; সফটওয়্যার শুধু গণনা করে।',
    steps: [
      ['বিল যোগ করুন', 'বিদ্যুৎ, গ্যাস বা জ্বালানির বিল আপলোড করুন, অথবা সংখ্যাগুলো লিখুন। লেখা শনাক্তকরণ যা পড়তে পারে তা প্রস্তাব করে।', 'যা পাবেন: সংরক্ষিত নথি ও প্রস্তাবিত মান।'],
      ['প্রতিটি মান মেলান', 'প্রতিটি মান বিলের সঙ্গে মেলান। দরকার হলে ঠিক করে জমা দিন। একজন মানুষ নিশ্চিত না করলে কিছুই লেজারে ওঠে না।', 'যা পাবেন: বিলের সঙ্গে যুক্ত একটি কার্যক্রম রেকর্ড।'],
      ['দ্বিতীয় একজন অনুমোদন দেন', 'যিনি রেকর্ড জমা দেন তিনি নিজে অনুমোদন দিতে পারেন না। একজন পর্যালোচক অনুমোদন দেন, অথবা কারণসহ ফেরত পাঠান।', 'যা পাবেন: দুজনের নামসহ অনুমোদিত রেকর্ড।'],
      ['হিসাব করুন', 'সার্ভার অনুমোদিত কার্যক্রমকে অনুমোদিত নিঃসরণ গুণক দিয়ে নির্ভুল দশমিকে গুণ করে। গুণক না থাকলে তা জানানো হয়, অনুমান করা হয় না।', 'যা পাবেন: স্কোপ ১ ও ২ মোট, প্রতিটি লাইনের সূত্রসহ।'],
      ['লক ও প্রতিবেদন', 'আরেকজন ব্যক্তি সময়কালটি লক করেন। লক করা প্রতিবেদন পরে আবার নিলেও একই থাকে। পরের সংশোধনে নতুন সংস্করণ তৈরি হয়।', 'যা পাবেন: এমন প্রতিবেদন যার প্রতিটি মোট থেকে বিলে ফেরা যায়।'],
    ],
    notTitle: 'এটি যা করে না',
    not: ['কার্বন ক্রেডিট ইস্যু, বিক্রি বা যাচাই করে না।', 'সেন্সর, মিটার বা কোনো সরকারি রেজিস্ট্রির সঙ্গে যুক্ত নয়।', 'স্বীকৃত যাচাইকারীর বিকল্প নয়। এখনো কোনো নিরীক্ষক পদ্ধতিটি পর্যালোচনা করেননি।'],
    demo: 'কাল্পনিক কোম্পানি দিয়ে দেখুন', limits: 'কী কাজ করে আর কী করে না, দেখুন',
  },
};

export default function HowItWorks() {
  const { i18n } = useTranslation();
  const text = TEXT[i18n.language?.startsWith('bn') ? 'bn' : 'en'];
  return (
    <div className="mx-auto w-full max-w-4xl px-6 pb-16 pt-12 sm:pt-16 lg:px-12">
      <PageHeader title={text.title} description={text.intro} />
      <ol className="mt-8 divide-y divide-border-subtle border-y border-border-subtle">
        {text.steps.map(([title, body, result], i) => (
          <li key={title} className="grid gap-x-8 gap-y-2 py-7 sm:grid-cols-[3rem_1fr]">
            <span aria-hidden="true" className="text-3xl font-bold tabular-nums text-accent">{(i + 1).toLocaleString(i18n.language?.startsWith('bn') ? 'bn-BD' : 'en')}</span>
            <div>
              <h2 className="text-xl font-bold text-fg-primary">{title}</h2>
              <p className="mt-2 max-w-prose text-base leading-relaxed text-fg-secondary">{body}</p>
              <p className="mt-2 text-ui font-semibold text-fg-primary">{result}</p>
            </div>
          </li>
        ))}
      </ol>
      <h2 className="mt-10 text-xl font-bold text-fg-primary">{text.notTitle}</h2>
      <ul className="mt-3 max-w-prose list-disc space-y-2 pl-5 text-base leading-relaxed text-fg-secondary">
        {text.not.map((line) => <li key={line}>{line}</li>)}
      </ul>
      <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-3 text-ui font-semibold">
        <Link href="/platform/esg" className="inline-flex min-h-[44px] items-center rounded-control bg-accent px-4 text-fg-inverse focus-ring-standard">{text.demo}</Link>
        <Link href="/company/trust#capabilities" className="inline-flex min-h-[44px] items-center text-accent underline underline-offset-4 focus-ring-standard">{text.limits}</Link>
      </div>
    </div>
  );
}
