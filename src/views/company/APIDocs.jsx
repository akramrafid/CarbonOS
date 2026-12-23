'use client';

import React from 'react';
import { useTranslation } from 'react-i18next';
import { PublicLinks, PublicSection, PublicShell } from '../../components/marketing/PublicPage';

const TEXT = {
  en: {
    title: 'API guide',
    intro: 'The main routes of the ESG service, for developers. The workspace uses the same routes.',
    access: ['Access', 'Every route except the health checks needs a signed-in user. The service looks up that user’s membership and role itself, and ignores a role written in the token. The demonstration gives out short-lived sessions for a fictional company.'],
    routes: 'Main routes', needs: 'Needs', anyone: 'nothing',
    purpose: ['Is the process running?', 'Can the service reach its database and storage?', 'Open a demonstration workspace, when that is switched on.', 'Add a document that the Copilot may quote.', 'Ask a question. The answer lists its sources, or says there is not enough evidence.', 'Create a draft activity record.', 'Calculate a reporting period from approved records.', 'Read the log of Copilot questions and document readings.'],
    example: 'Example', links: [['Open the demonstration workspace', '/platform/esg'], ['Technology', '/technology']],
  },
  bn: {
    title: 'এপিআই নির্দেশিকা',
    intro: 'ডেভেলপারদের জন্য ইএসজি সেবার মূল রুটগুলো। ওয়ার্কস্পেসও একই রুট ব্যবহার করে।',
    access: ['প্রবেশাধিকার', 'হেলথ চেক ছাড়া প্রতিটি রুটে সাইন-ইন করা ব্যবহারকারী লাগে। সেবা নিজেই ব্যবহারকারীর সদস্যপদ ও ভূমিকা খুঁজে নেয়, টোকেনে লেখা ভূমিকা মানে না। প্রদর্শনীতে একটি কাল্পনিক কোম্পানির জন্য অল্প সময়ের সেশন দেওয়া হয়।'],
    routes: 'মূল রুট', needs: 'লাগবে', anyone: 'কিছু না',
    purpose: ['প্রসেসটি চলছে কি না।', 'সেবা তার ডেটাবেস ও স্টোরেজে পৌঁছাতে পারছে কি না।', 'প্রদর্শনী ওয়ার্কস্পেস খোলে, যদি তা চালু থাকে।', 'কোপাইলট উদ্ধৃত করতে পারে এমন নথি যোগ করে।', 'প্রশ্ন করে। উত্তরে উৎস থাকে, অথবা বলা হয় যথেষ্ট প্রমাণ নেই।', 'কার্যক্রমের একটি খসড়া রেকর্ড তৈরি করে।', 'অনুমোদিত রেকর্ড থেকে একটি সময়কালের হিসাব করে।', 'কোপাইলটের প্রশ্ন ও নথি পড়ার লগ দেখায়।'],
    example: 'উদাহরণ', links: [['প্রদর্শনী ওয়ার্কস্পেস খুলুন', '/platform/esg'], ['প্রযুক্তি', '/technology']],
  },
};
const ROUTES = [
  ['GET', '/healthz'], ['GET', '/readyz'], ['POST', '/api/esg/demo/session'], ['POST', '/api/esg/ingest', 'write'], ['POST', '/api/esg/query', 'read'],
  ['POST', '/api/esg/activities', 'write'], ['POST', '/api/esg/periods/{period_id}/calculate', 'write'], ['GET', '/api/esg/audit-trail', 'review'],
];
const QUERY_EXAMPLE = `curl --request POST "$CARBONOS_API_URL/api/esg/query" \\
  --header "Authorization: Bearer $CARBONOS_ACCESS_TOKEN" \\
  --header "X-Organization-Id: $CARBONOS_ORGANIZATION_ID" \\
  --header "Content-Type: application/json" \\
  --data '{"query":"What does the uploaded policy say about boiler inspections?","corpus":"tenant_docs"}'`;

export default function APIDocs() {
  const { i18n } = useTranslation();
  const text = TEXT[i18n.language?.startsWith('bn') ? 'bn' : 'en'];
  return (
    <PublicShell title={text.title} intro={text.intro}>
      <PublicSection title={text.access[0]} body={text.access[1]} />
      <PublicSection title={text.routes}>
        <ul className="mt-3 divide-y divide-border-subtle border-y border-border-subtle">
          {ROUTES.map(([method, path, permission], i) => (
            <li key={path} className="py-3">
              <code className="break-all text-ui font-semibold text-fg-primary">{method} {path}</code>
              <p className="mt-1 text-base text-fg-secondary">{text.purpose[i]} <span className="text-ui">({text.needs}: {permission ? <code>{permission}</code> : text.anyone})</span></p>
            </li>
          ))}
        </ul>
      </PublicSection>
      <PublicSection title={text.example}>
        <pre tabIndex={0} aria-label={text.example} className="mt-3 overflow-x-auto rounded-surface border border-border-subtle bg-bg-surface p-5 text-ui text-fg-secondary focus-ring-standard"><code>{QUERY_EXAMPLE}</code></pre>
      </PublicSection>
      <PublicLinks links={text.links} />
    </PublicShell>
  );
}
