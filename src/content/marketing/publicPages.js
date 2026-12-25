/**
 * Text of the plain public pages, English and Bangla in the same shape (tests/js/publicPages.test.mjs).
 * Say only what exists today. The status shown on a page comes from inference/capabilities.json.
 * Section parts, all optional: body, rows [[term, description]], list [line]. `links` are [label, href].
 */
const sector = {
  en: {
    today: 'What CarbonOS does today', needs: 'What a real project would need', reading: 'A published method to read first',
    unchecked: 'We have not checked whether this method is open to new projects.',
    links: [['See every capability and its status', '/company/trust#capabilities'], ['How the ledger works', '/how-it-works']],
  },
  bn: {
    today: 'CarbonOS এখন যা করে', needs: 'আসল প্রকল্পের জন্য যা লাগবে', reading: 'আগে পড়ার মতো একটি প্রকাশিত পদ্ধতি',
    unchecked: 'এই পদ্ধতিতে এখন নতুন প্রকল্প নেওয়া হয় কি না, তা আমরা যাচাই করিনি।',
    links: [['প্রতিটি সক্ষমতার অবস্থা দেখুন', '/company/trust#capabilities'], ['লেজার কীভাবে কাজ করে', '/how-it-works']],
  },
};
const sectorPage = (lang, { title, intro, capability, today, needs, method }) => ({
  title, intro, capability, links: sector[lang].links,
  sections: [
    { title: sector[lang].today, body: today },
    { title: sector[lang].needs, list: needs },
    { title: sector[lang].reading, body: `${method}. ${sector[lang].unchecked}` },
  ],
});

const en = {
  about: {
    title: 'About CarbonOS',
    intro: 'CarbonOS helps organisations in Bangladesh turn bills and records into an emissions inventory that someone else can check.',
    sections: [
      { title: 'Why it exists', body: 'Buyers and lenders now ask factories for carbon data. Most of that data sits on paper bills and in spreadsheets, so a reported total is hard to trace. CarbonOS keeps the bill, the person who checked it and the calculation together.' },
      { title: 'Where it stands', list: ['It is a working prototype. The demonstration company is fictional.', 'No auditor has reviewed the calculation method.', 'Forest, crop and satellite tools are experiments, and are labelled that way.'] },
      { title: 'What it is not', list: ['It is not a government agency, a carbon registry or an accredited verifier.', 'It cannot issue carbon credits.', 'Its figures need an independent check before a filing or a public claim.'] },
    ],
    links: [['What works, and what does not', '/company/trust'], ['Our proposal for a pilot in Bangladesh', '/bangladesh-pilot']],
  },
  technology: {
    title: 'Technology',
    intro: 'How a bill travels through the system, and which part does the arithmetic.',
    sections: [
      { title: 'The parts', rows: [
        ['Web app', 'Shows records and collects decisions. It does not calculate official totals.'],
        ['ESG service', 'A Python service that stores records, checks who may do what, and calculates in exact decimals.'],
        ['Database', 'PostgreSQL. It refuses changes to locked reports and to the audit trail.'],
        ['Document reading', 'Text recognition runs on the ESG service and suggests values. A person confirms each one.'],
        ['Copilot', 'Answers questions from stored documents and shows its sources. It cannot change the ledger.'],
        ['Map and crop tools', 'Separate and experimental. Nothing they produce reaches the ledger.'],
      ] },
      { title: 'Rules the software enforces', list: ['The person who submits a record cannot approve it.', 'The person who prepares a calculation cannot lock it.', 'A missing factor or bill is listed, never guessed.', 'Every total can be opened down to its formula, factor and bill.'] },
      { title: 'Limits', list: ['No sensor, meter or registry is connected.', 'No outside party has tested the security or the method.'] },
    ],
    links: [['Methods and standards', '/company/framework-docs'], ['API guide', '/company/api-docs'], ['Open the demonstration workspace', '/platform/esg']],
  },
  frameworks: {
    title: 'Methods and standards',
    intro: 'Which published standards the software follows, and how far. Following a standard is not the same as being approved under it.',
    sections: [
      { title: 'Used in the ledger', rows: [
        ['GHG Protocol Corporate Standard', 'Scope 1 and 2 follow its structure, with location-based and market-based Scope 2 kept apart. No auditor has reviewed this.'],
        ['GHG Protocol Scope 3', 'Only the categories a user enters are counted. It is not a full Scope 3 inventory.'],
        ['IPCC 2006 Guidelines', 'Source of the fuel factors in the demonstration, and of the method that combines uncertainty.'],
      ] },
      { title: 'Drafts only', rows: [
        ['GRI, IFRS S2, ESRS and TNFD', 'The software maps locked figures to their questions and lists the gaps. An expert still has to review the mapping.'],
      ] },
      { title: 'Not offered', rows: [
        ['EU CBAM', 'The export was withdrawn because it followed old rules and could count emissions twice.'],
        ['Paris Agreement Article 6', 'There is no connection to any national or international registry.'],
        ['Verra VM0033, VM0044 and VM0047', 'Background for our forest and biochar experiments. No project has been validated under them.'],
      ] },
    ],
    links: [['What works, and what does not', '/company/trust'], ['Open the demonstration workspace', '/platform/esg']],
  },
  careers: {
    title: 'Careers',
    intro: 'There are no open positions at the moment.',
    sections: [{ title: 'If a position opens', body: 'It will be listed here with its duties and terms. This page does not collect CVs or personal data.' }],
    links: [['About CarbonOS', '/company/about'], ['Technology', '/technology']],
  },
  privacy: {
    title: 'How data is handled',
    intro: 'A plain description of what the software does with data today. It is not a legal privacy policy: a lawyer has not reviewed it, and one is needed before real company data is used.',
    sections: [
      { title: 'In your browser', rows: [
        ['Language', 'A cookie remembers English or Bangla for a year.'],
        ['Theme and organisation', 'Local storage remembers the light or dark theme and the last organisation you opened.'],
        ['Pilot form', 'Your answers stay in the browser tab. The page sends nothing.'],
      ] },
      { title: 'On the server', rows: [
        ['Bills and records', 'Stored by the ESG service under your organisation. Other organisations cannot open them.'],
        ['Audit trail', 'Records who did what and when. It cannot be edited, so names in it stay.'],
        ['Demonstration workspace', 'Fictional data in a separate temporary workspace.'],
      ] },
      { title: 'Outside services', rows: [
        ['Map', 'The map page loads its background images from Esri and Amazon, which then see your IP address.'],
        ['AI model', 'Off unless the operator sets it up. When on, the relevant text or page image goes to Google Gemini.'],
        ['Selling data', 'The software contains no advertising or tracking code.'],
      ] },
      { title: 'Not decided yet', body: 'Hosting country, how long data is kept, how deletion requests are handled, and contracts with service providers.' },
    ],
    links: [['Terms and service status', '/company/terms'], ['What works, and what does not', '/company/trust']],
  },
  terms: {
    title: 'Terms and service status',
    intro: 'CarbonOS is offered as a demonstration. There is no commercial service agreement yet, and a lawyer has not reviewed this page.',
    sections: [
      { title: 'Using the demonstration', list: ['Use it only to evaluate the software. Do not upload confidential documents.', 'Demonstration data may be deleted at any time.', 'It may be unavailable without notice.'] },
      { title: 'Using the results', list: ['Do not use demonstration figures in a filing, a contract or a public claim.', 'Nobody outside CarbonOS has checked these figures.', 'CarbonOS does not trade, issue or register carbon credits.'] },
      { title: 'Before a real company uses it', body: 'A written agreement must cover responsibility, data protection, support and the law that applies.' },
    ],
    links: [['How data is handled', '/company/privacy'], ['Request a pilot', '/pilot']],
  },
  'sectors/solar-irrigation': sectorPage('en', {
    title: 'Solar irrigation', capability: 'solar_mrv',
    intro: 'Solar pumps can replace diesel pumps on farms. The saving depends on how much diesel is really displaced.',
    today: 'There is an experimental tool that checks uploaded meter readings from rooftop solar. There is nothing for irrigation pumps, and no meter is connected.',
    needs: ['A record of diesel use before the change', 'Metered output from each pump', 'Evidence that the diesel pump is no longer used', 'An accredited verifier'],
    method: 'CDM AMS-I.A, electricity generation by the user',
  }),
  'sectors/rice-methane': sectorPage('en', {
    title: 'Rice methane', capability: 'sector_projects',
    intro: 'Flooded rice fields release methane. Letting the field dry at set times, known as alternate wetting and drying, can lower it.',
    today: 'Water levels and other field records can be kept in the Earth Observatory, which shows what is still missing. No methane figure is calculated.',
    needs: ['Water-level records for each field', 'A comparison field with normal flooding', 'Yield, fertiliser and soil records, because drying can raise nitrous oxide', 'An accredited verifier'],
    method: 'Verra VM0051 version 1.1, improved management in rice production systems. The older CDM method AMS-III.AU was inactivated for Verra projects in March 2023.',
  }),
  'sectors/clean-cookstoves': sectorPage('en', {
    title: 'Clean cookstoves', capability: 'sector_projects',
    intro: 'A better stove burns less wood. The result depends on whether families keep using it.',
    today: 'Nothing is calculated for cookstoves. This page is background reading.',
    needs: ['Kitchen tests of fuel use before and after', 'Surveys that show the stove is still in use', 'A defensible figure for how much wood is not regrown', 'An accredited verifier'],
    method: 'Gold Standard, technologies and practices to displace decentralised thermal energy consumption',
  }),
  'sectors/waste-to-energy': sectorPage('en', {
    title: 'Waste to energy', capability: 'sector_projects',
    intro: 'Organic waste in a landfill releases methane. Capturing it, or treating the waste another way, can avoid that.',
    today: 'Nothing is calculated for waste projects, and no plant is connected. This page is background reading.',
    needs: ['Weighed and sorted waste records', 'Metered gas flow and methane content', 'Evidence of what would have happened to the waste', 'An accredited verifier'],
    method: 'CDM ACM0022, alternative waste treatment processes',
  }),
  'sectors/mangrove-carbon': sectorPage('en', {
    title: 'Mangrove carbon', capability: 'forest_biomass',
    intro: 'Mangroves store carbon in trees and soil. A project earns credit only for a measured change, not for carbon that is already there.',
    today: 'The Earth Observatory shows dated satellite images of a coast and where they changed. It gives no amount of biomass or carbon, because no model was tested against field plots in Bangladesh.',
    needs: ['Field plots that measure trees and soil', 'A baseline of what would happen without the project', 'Rights to the land and the consent of local people', 'An accredited verifier'],
    method: 'Verra VM0033, tidal wetland and seagrass restoration',
  }),
  'sectors/brick-kilns': sectorPage('en', {
    title: 'Brick kilns', capability: 'sector_projects',
    intro: 'Kilns burn coal and wood. Improved designs can use less fuel for each brick.',
    today: 'A kiln can record its electricity, diesel and wood in the ledger. Coal is not supported yet, and nothing is calculated for kiln upgrade projects.',
    needs: ['Fuel weighed and tested for energy content', 'Counts of bricks fired', 'Fuel use per brick before and after the change', 'An accredited verifier'],
    method: 'CDM AMS-III.Z, fuel switch, process improvement and energy efficiency in brick manufacture',
  }),
};

const bn = {
  about: {
    title: 'CarbonOS সম্পর্কে',
    intro: 'CarbonOS বাংলাদেশের প্রতিষ্ঠানগুলোকে বিল ও রেকর্ড থেকে এমন একটি নিঃসরণ হিসাব তৈরি করতে সাহায্য করে, যা অন্য কেউ মিলিয়ে দেখতে পারেন।',
    sections: [
      { title: 'কেন এটি দরকার', body: 'ক্রেতা ও ঋণদাতারা এখন কারখানার কাছে কার্বনের তথ্য চান। বেশির ভাগ তথ্য থাকে কাগজের বিল আর স্প্রেডশিটে, তাই মোট সংখ্যাটি কোথা থেকে এল তা বের করা কঠিন। CarbonOS বিল, যিনি তা মিলিয়েছেন এবং হিসাব একসঙ্গে রাখে।' },
      { title: 'এখন কোন অবস্থায় আছে', list: ['এটি একটি কার্যকর প্রোটোটাইপ। প্রদর্শনীর কোম্পানিটি কাল্পনিক।', 'কোনো নিরীক্ষক হিসাবের পদ্ধতি পর্যালোচনা করেননি।', 'বন, ফসল ও স্যাটেলাইটের টুলগুলো পরীক্ষামূলক, এবং সেভাবেই চিহ্নিত।'] },
      { title: 'এটি যা নয়', list: ['এটি সরকারি সংস্থা, কার্বন রেজিস্ট্রি বা স্বীকৃত যাচাইকারী নয়।', 'এটি কার্বন ক্রেডিট ইস্যু করতে পারে না।', 'কোথাও জমা দেওয়া বা প্রকাশ করার আগে এর সংখ্যা স্বাধীনভাবে যাচাই করাতে হবে।'] },
    ],
    links: [['কী কাজ করে, আর কী করে না', '/company/trust'], ['বাংলাদেশে পাইলটের প্রস্তাব', '/bangladesh-pilot']],
  },
  technology: {
    title: 'প্রযুক্তি',
    intro: 'একটি বিল সিস্টেমের মধ্য দিয়ে কীভাবে যায়, আর গণনা করে কোন অংশ।',
    sections: [
      { title: 'অংশগুলো', rows: [
        ['ওয়েব অ্যাপ', 'রেকর্ড দেখায় ও সিদ্ধান্ত নেয়। চূড়ান্ত মোট এখানে গণনা হয় না।'],
        ['ESG সেবা', 'পাইথনে তৈরি সেবা। রেকর্ড রাখে, কে কী করতে পারেন তা যাচাই করে এবং নির্ভুল দশমিকে গণনা করে।'],
        ['ডেটাবেস', 'PostgreSQL। লক করা প্রতিবেদন ও নিরীক্ষা রেকর্ড বদলাতে দেয় না।'],
        ['নথি পড়া', 'লেখা শনাক্তকরণ ESG সেবাতেই চলে এবং মান প্রস্তাব করে। প্রতিটি মান একজন মানুষ নিশ্চিত করেন।'],
        ['কোপাইলট', 'সংরক্ষিত নথি থেকে উত্তর দেয় ও উৎস দেখায়। লেজার বদলাতে পারে না।'],
        ['মানচিত্র ও ফসলের টুল', 'আলাদা ও পরীক্ষামূলক। এগুলোর কোনো ফল লেজারে যায় না।'],
      ] },
      { title: 'সফটওয়্যার যে নিয়ম মানায়', list: ['যিনি রেকর্ড জমা দেন তিনি অনুমোদন দিতে পারেন না।', 'যিনি হিসাব তৈরি করেন তিনি লক করতে পারেন না।', 'ফ্যাক্টর বা বিল না থাকলে তা জানানো হয়, অনুমান করা হয় না।', 'প্রতিটি মোট থেকে তার সূত্র, ফ্যাক্টর ও বিল পর্যন্ত যাওয়া যায়।'] },
      { title: 'সীমাবদ্ধতা', list: ['কোনো সেন্সর, মিটার বা রেজিস্ট্রি যুক্ত নেই।', 'বাইরের কেউ নিরাপত্তা বা পদ্ধতি পরীক্ষা করেননি।'] },
    ],
    links: [['পদ্ধতি ও মানদণ্ড', '/company/framework-docs'], ['API নির্দেশিকা', '/company/api-docs'], ['প্রদর্শনী ওয়ার্কস্পেস খুলুন', '/platform/esg']],
  },
  frameworks: {
    title: 'পদ্ধতি ও মানদণ্ড',
    intro: 'সফটওয়্যার কোন প্রকাশিত মানদণ্ড কতটা অনুসরণ করে। মানদণ্ড অনুসরণ করা আর তার অনুমোদন পাওয়া এক কথা নয়।',
    sections: [
      { title: 'লেজারে ব্যবহৃত', rows: [
        ['GHG Protocol Corporate Standard', 'Scope 1 ও 2 এর কাঠামো মেনে চলে। অবস্থান-ভিত্তিক ও বাজার-ভিত্তিক Scope 2 আলাদা রাখা হয়। কোনো নিরীক্ষক এটি পর্যালোচনা করেননি।'],
        ['GHG Protocol Scope 3', 'ব্যবহারকারী যেসব ক্যাটাগরি দেন শুধু সেগুলোই গোনা হয়। এটি পূর্ণ Scope 3 হিসাব নয়।'],
        ['IPCC 2006 Guidelines', 'প্রদর্শনীর জ্বালানি ফ্যাক্টরের উৎস, এবং অনিশ্চয়তা একত্র করার পদ্ধতির উৎস।'],
      ] },
      { title: 'শুধু খসড়া', rows: [
        ['GRI, IFRS S2, ESRS ও TNFD', 'সফটওয়্যার লক করা সংখ্যাগুলো এদের প্রশ্নের সঙ্গে মেলায় ও ঘাটতির তালিকা দেয়। এই মিল একজন বিশেষজ্ঞকে পর্যালোচনা করতে হবে।'],
      ] },
      { title: 'যা দেওয়া হয় না', rows: [
        ['EU CBAM', 'রপ্তানি ফাইলটি প্রত্যাহার করা হয়েছে। এটি পুরোনো নিয়ম মানত এবং একই নিঃসরণ দুবার গুনতে পারত।'],
        ['প্যারিস চুক্তির অনুচ্ছেদ 6', 'কোনো জাতীয় বা আন্তর্জাতিক রেজিস্ট্রির সঙ্গে সংযোগ নেই।'],
        ['Verra VM0033, VM0044 ও VM0047', 'আমাদের বন ও বায়োচার পরীক্ষার পটভূমি। এগুলোর অধীনে কোনো প্রকল্প যাচাই হয়নি।'],
      ] },
    ],
    links: [['কী কাজ করে, আর কী করে না', '/company/trust'], ['প্রদর্শনী ওয়ার্কস্পেস খুলুন', '/platform/esg']],
  },
  careers: {
    title: 'চাকরি',
    intro: 'এখন কোনো পদ খালি নেই।',
    sections: [{ title: 'পদ খালি হলে', body: 'দায়িত্ব ও শর্তসহ এখানে জানানো হবে। এই পাতা জীবনবৃত্তান্ত বা ব্যক্তিগত তথ্য নেয় না।' }],
    links: [['CarbonOS সম্পর্কে', '/company/about'], ['প্রযুক্তি', '/technology']],
  },
  privacy: {
    title: 'তথ্য কীভাবে রাখা হয়',
    intro: 'সফটওয়্যার এখন তথ্য নিয়ে কী করে, তার সহজ বর্ণনা। এটি আইনি গোপনীয়তা নীতি নয়: কোনো আইনজীবী এটি দেখেননি, এবং আসল কোম্পানির তথ্য ব্যবহারের আগে তা দেখাতে হবে।',
    sections: [
      { title: 'আপনার ব্রাউজারে', rows: [
        ['ভাষা', 'একটি কুকি এক বছর ধরে ইংরেজি বা বাংলা মনে রাখে।'],
        ['থিম ও প্রতিষ্ঠান', 'লোকাল স্টোরেজ লাইট বা ডার্ক থিম এবং শেষ খোলা প্রতিষ্ঠান মনে রাখে।'],
        ['পাইলট ফরম', 'আপনার উত্তর ব্রাউজারের ট্যাবেই থাকে। পাতাটি কিছুই পাঠায় না।'],
      ] },
      { title: 'সার্ভারে', rows: [
        ['বিল ও রেকর্ড', 'ESG সেবায় আপনার প্রতিষ্ঠানের অধীনে থাকে। অন্য প্রতিষ্ঠান এগুলো খুলতে পারে না।'],
        ['নিরীক্ষা রেকর্ড', 'কে কখন কী করেছেন তা রাখে। এটি বদলানো যায় না, তাই এতে থাকা নাম থেকে যায়।'],
        ['প্রদর্শনী ওয়ার্কস্পেস', 'আলাদা অস্থায়ী ওয়ার্কস্পেসে কাল্পনিক তথ্য।'],
      ] },
      { title: 'বাইরের সেবা', rows: [
        ['মানচিত্র', 'মানচিত্রের পাতা পেছনের ছবি আনে Esri ও Amazon থেকে। তারা তখন আপনার আইপি ঠিকানা দেখতে পায়।'],
        ['এআই মডেল', 'পরিচালনাকারী চালু না করলে বন্ধ থাকে। চালু থাকলে প্রাসঙ্গিক লেখা বা পাতার ছবি Google Gemini-তে যায়।'],
        ['তথ্য বিক্রি', 'সফটওয়্যারে বিজ্ঞাপন বা ট্র্যাকিংয়ের কোনো কোড নেই।'],
      ] },
      { title: 'এখনো ঠিক হয়নি', body: 'কোন দেশে হোস্ট হবে, তথ্য কত দিন রাখা হবে, মুছে ফেলার অনুরোধ কীভাবে সামলানো হবে, এবং সেবাদাতাদের সঙ্গে চুক্তি।' },
    ],
    links: [['শর্ত ও সেবার অবস্থা', '/company/terms'], ['কী কাজ করে, আর কী করে না', '/company/trust']],
  },
  terms: {
    title: 'শর্ত ও সেবার অবস্থা',
    intro: 'CarbonOS এখন প্রদর্শনী হিসেবে দেওয়া হচ্ছে। এখনো কোনো বাণিজ্যিক সেবাচুক্তি নেই, এবং কোনো আইনজীবী এই পাতা দেখেননি।',
    sections: [
      { title: 'প্রদর্শনী ব্যবহার', list: ['শুধু সফটওয়্যার যাচাই করতে ব্যবহার করুন। গোপন নথি আপলোড করবেন না।', 'প্রদর্শনীর তথ্য যেকোনো সময় মুছে ফেলা হতে পারে।', 'না জানিয়েও এটি বন্ধ থাকতে পারে।'] },
      { title: 'ফলাফল ব্যবহার', list: ['প্রদর্শনীর সংখ্যা কোথাও জমা দেওয়া, চুক্তি বা প্রকাশ্য দাবিতে ব্যবহার করবেন না।', 'CarbonOS-এর কোনো সংখ্যা স্বাধীনভাবে যাচাই করা নয়।', 'CarbonOS কার্বন ক্রেডিট কেনাবেচা, ইস্যু বা নিবন্ধন করে না।'] },
      { title: 'আসল কোম্পানি ব্যবহারের আগে', body: 'দায়িত্ব, তথ্য সুরক্ষা, সহায়তা ও প্রযোজ্য আইন নিয়ে লিখিত চুক্তি লাগবে।' },
    ],
    links: [['তথ্য কীভাবে রাখা হয়', '/company/privacy'], ['পাইলটের অনুরোধ', '/pilot']],
  },
  'sectors/solar-irrigation': sectorPage('bn', {
    title: 'সৌর সেচ', capability: 'solar_mrv',
    intro: 'খামারে ডিজেল পাম্পের বদলে সৌর পাম্প বসানো যায়। কতটা সাশ্রয় হবে তা নির্ভর করে আসলে কতটা ডিজেল কমল তার ওপর।',
    today: 'ছাদের সৌরবিদ্যুতের আপলোড করা মিটার রিডিং পরীক্ষার একটি পরীক্ষামূলক টুল আছে। সেচ পাম্পের জন্য কিছু নেই, এবং কোনো মিটার যুক্ত নয়।',
    needs: ['পরিবর্তনের আগের ডিজেল ব্যবহারের রেকর্ড', 'প্রতিটি পাম্পের মিটারে মাপা উৎপাদন', 'ডিজেল পাম্প আর চলে না তার প্রমাণ', 'একজন স্বীকৃত যাচাইকারী'],
    method: 'CDM AMS-I.A, ব্যবহারকারীর নিজের বিদ্যুৎ উৎপাদন',
  }),
  'sectors/rice-methane': sectorPage('bn', {
    title: 'ধানখেতের মিথেন', capability: 'sector_projects',
    intro: 'ডুবে থাকা ধানখেত থেকে মিথেন বের হয়। নির্দিষ্ট সময়ে খেত শুকাতে দিলে তা কমতে পারে।',
    today: 'পানির উচ্চতা ও মাঠের অন্য রেকর্ড আর্থ অবজারভেটরিতে রাখা যায়, সেখানে কী বাকি তা-ও দেখা যায়। মিথেনের কোনো পরিমাণ গণনা করা হয় না।',
    needs: ['প্রতিটি খেতের পানির উচ্চতার রেকর্ড', 'তুলনার জন্য স্বাভাবিকভাবে ডোবানো একটি খেত', 'ফলন, সার ও মাটির রেকর্ড, কারণ শুকালে নাইট্রাস অক্সাইড বাড়তে পারে', 'একজন স্বীকৃত যাচাইকারী'],
    method: 'Verra VM0051 সংস্করণ 1.1, ধান চাষের উন্নত ব্যবস্থাপনা। আগের CDM পদ্ধতি AMS-III.AU 2023 সালের মার্চে Verra প্রকল্পের জন্য বন্ধ হয়েছে।',
  }),
  'sectors/clean-cookstoves': sectorPage('bn', {
    title: 'উন্নত চুলা', capability: 'sector_projects',
    intro: 'ভালো চুলায় কম কাঠ লাগে। ফল নির্ভর করে পরিবারগুলো সেটি ব্যবহার করে যায় কি না তার ওপর।',
    today: 'চুলার জন্য কিছু গণনা করা হয় না। এই পাতা শুধু পড়ার জন্য।',
    needs: ['আগে ও পরে জ্বালানি ব্যবহারের রান্নাঘর পরীক্ষা', 'চুলাটি এখনো চলছে তা দেখানো জরিপ', 'কতটা কাঠ আবার গজায় না তার গ্রহণযোগ্য হিসাব', 'একজন স্বীকৃত যাচাইকারী'],
    method: 'Gold Standard, বিকেন্দ্রীভূত তাপশক্তির ব্যবহার কমানোর প্রযুক্তি ও চর্চা',
  }),
  'sectors/waste-to-energy': sectorPage('bn', {
    title: 'বর্জ্য থেকে শক্তি', capability: 'sector_projects',
    intro: 'ভাগাড়ের জৈব বর্জ্য থেকে মিথেন বের হয়। তা ধরে রাখলে বা বর্জ্য অন্যভাবে শোধন করলে এটি এড়ানো যায়।',
    today: 'বর্জ্য প্রকল্পের জন্য কিছু গণনা করা হয় না, কোনো প্ল্যান্টও যুক্ত নেই। এই পাতা শুধু পড়ার জন্য।',
    needs: ['ওজন করা ও বাছাই করা বর্জ্যের রেকর্ড', 'মিটারে মাপা গ্যাসের প্রবাহ ও মিথেনের পরিমাণ', 'প্রকল্প না হলে বর্জ্যের কী হতো তার প্রমাণ', 'একজন স্বীকৃত যাচাইকারী'],
    method: 'CDM ACM0022, বর্জ্য শোধনের বিকল্প প্রক্রিয়া',
  }),
  'sectors/mangrove-carbon': sectorPage('bn', {
    title: 'ম্যানগ্রোভের কার্বন', capability: 'forest_biomass',
    intro: 'ম্যানগ্রোভ গাছ ও মাটিতে কার্বন জমা রাখে। প্রকল্প ক্রেডিট পায় শুধু মাপা পরিবর্তনের জন্য, আগে থেকে থাকা কার্বনের জন্য নয়।',
    today: 'আর্থ অবজারভেটরি উপকূলের তারিখসহ স্যাটেলাইট ছবি ও কোথায় বদলেছে তা দেখায়। এটি জৈবভর বা কার্বনের কোনো পরিমাণ দেয় না, কারণ বাংলাদেশের মাঠের প্লটের সঙ্গে কোনো মডেল পরীক্ষা হয়নি।',
    needs: ['গাছ ও মাটি মাপা মাঠের প্লট', 'প্রকল্প না হলে কী হতো তার ভিত্তিরেখা', 'জমির অধিকার ও স্থানীয় মানুষের সম্মতি', 'একজন স্বীকৃত যাচাইকারী'],
    method: 'Verra VM0033, জোয়ারভাটার জলাভূমি ও সিগ্রাস পুনরুদ্ধার',
  }),
  'sectors/brick-kilns': sectorPage('bn', {
    title: 'ইটভাটা', capability: 'sector_projects',
    intro: 'ভাটায় কয়লা ও কাঠ পোড়ে। উন্নত নকশায় প্রতি ইটে কম জ্বালানি লাগতে পারে।',
    today: 'একটি ভাটা লেজারে তার বিদ্যুৎ, ডিজেল ও কাঠের রেকর্ড রাখতে পারে। কয়লা এখনো রাখা যায় না, আর ভাটা উন্নয়ন প্রকল্পের জন্য কিছু গণনা করা হয় না।',
    needs: ['ওজন করা ও শক্তিমান পরীক্ষা করা জ্বালানি', 'পোড়ানো ইটের সংখ্যা', 'পরিবর্তনের আগে ও পরে ইটপ্রতি জ্বালানি', 'একজন স্বীকৃত যাচাইকারী'],
    method: 'CDM AMS-III.Z, ইট তৈরিতে জ্বালানি বদল, প্রক্রিয়া উন্নয়ন ও শক্তি দক্ষতা',
  }),
};

export const PUBLIC_PAGES = { en, bn };
