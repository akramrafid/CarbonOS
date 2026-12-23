// The guided walk through CarbonOS for a meeting: real pages, one sentence each. The audience reads these captions, so
// they say what is on the screen and what it does not show. Loaded only while somebody presents.
// `show` is the part of the page that comes into view.
export const STEPS = [
  { id: 'what', href: '/' },
  { id: 'challenge', href: '/bangladesh-pilot', show: '#challenge' },
  { id: 'factory', href: '/platform/esg' },
  { id: 'bill', href: '/platform/esg?section=evidence&view=intake' },
  { id: 'approval', href: '/platform/esg?section=ledger&status=SUBMITTED' },
  { id: 'calculation', href: '/platform/esg?section=periods' },
  { id: 'gaps', href: '/platform/esg', show: '[data-coverage-gaps]' },
  { id: 'trace', href: '/platform/esg?section=periods', show: '[data-run-total]' },
  { id: 'pilot', href: '/bangladesh-pilot', show: '#proposal' },
];

export const PRESENTATION = {
  en: {
    label: 'Presentation', notice: 'Fictional company, real calculation. Not assured.', step: '{{n}} of {{total}}', back: 'Back', next: 'Next', end: 'End presentation',
    what: ['What CarbonOS is', 'Records of industrial emissions that an auditor, a buyer or a lender can check, from the utility bill to the report.'],
    challenge: ['The challenge', 'Exporters are asked for emissions data. Every fact on this page links to its source.'],
    factory: ['A fictional factory group', 'One total, how sure it is, what waits for a person, and which months have no record.'],
    bill: ['A bill becomes a record', 'The sample electricity bill is in Bangla. CarbonOS reads the values and shows where each one stands. A person confirms them.'],
    approval: ['A second person decides', 'Nobody can approve a record they entered. Change to “Reviewer” above to decide on this one.'],
    calculation: ['A real calculation', 'The accounting service calculates from approved records and approved factors. The browser calculates nothing.'],
    gaps: ['What is known and what is not', 'Missing months are named and never counted as zero.'],
    trace: ['From the report back to the bill', 'Open the report and choose a figure. It leads to the record, the people who entered and approved it, the factor and the bill.'],
    pilot: ['The pilot', 'This is a proposal. Nobody has approved or funded it.'],
  },
  bn: {
    label: 'উপস্থাপনা', notice: 'প্রতিষ্ঠান কাল্পনিক, হিসাব আসল। নিশ্চয়তা দেওয়া নয়।', step: '{{total}}টির মধ্যে {{n}}', back: 'আগে', next: 'পরে', end: 'উপস্থাপনা শেষ করুন',
    what: ['CarbonOS কী', 'শিল্পের নিঃসরণের এমন রেকর্ড, যা নিরীক্ষক, ক্রেতা বা ঋণদাতা ইউটিলিটি বিল থেকে প্রতিবেদন পর্যন্ত মিলিয়ে দেখতে পারেন।'],
    challenge: ['সমস্যা কোথায়', 'রপ্তানিকারকদের কাছে নিঃসরণের তথ্য চাওয়া হচ্ছে। এই পাতার প্রতিটি তথ্যের সঙ্গে উৎসের লিঙ্ক আছে।'],
    factory: ['একটি কাল্পনিক কারখানা', 'একটি মোট, সেটি কতটা নিশ্চিত, কোন কাজ মানুষের অপেক্ষায়, আর কোন মাসের রেকর্ড নেই।'],
    bill: ['বিল থেকে রেকর্ড', 'নমুনা বিদ্যুৎ বিলটি বাংলায়। CarbonOS মানগুলো পড়ে এবং কোনটি কোথায় আছে দেখায়। একজন মানুষ সেগুলো নিশ্চিত করেন।'],
    approval: ['সিদ্ধান্ত দেন আরেকজন', 'নিজের দেওয়া রেকর্ড কেউ নিজে অনুমোদন করতে পারেন না। সিদ্ধান্ত দিতে ওপরে “পর্যালোচক” বেছে নিন।'],
    calculation: ['আসল হিসাব', 'হিসাবরক্ষণ সেবা অনুমোদিত রেকর্ড ও অনুমোদিত ফ্যাক্টর থেকে হিসাব করে। ব্রাউজার কিছুই হিসাব করে না।'],
    gaps: ['কী জানা, কী অজানা', 'যে মাসের রেকর্ড নেই তার নাম দেখানো হয়, কখনো শূন্য ধরা হয় না।'],
    trace: ['প্রতিবেদন থেকে আবার বিলে', 'প্রতিবেদন খুলে একটি অঙ্ক বেছে নিন। সেখান থেকে রেকর্ড, কে দিয়েছেন ও কে অনুমোদন করেছেন, ফ্যাক্টর এবং বিলে যাওয়া যায়।'],
    pilot: ['পাইলট', 'এটি একটি প্রস্তাব। কেউ এখনো এটি অনুমোদন বা অর্থায়ন করেননি।'],
  },
};
