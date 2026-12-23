/** Text of /bangladesh-pilot, English and Bangla in the same shape (tests/js/publicPages.test.mjs). */
export const FACT_SOURCES = [
  'https://thefinancialexpress.com.bd/home/eu-share-erodes-as-bangladesh-rmg-exports-slip-164pc-to-3870b-in-fy26',
  'https://unfccc.int/sites/default/files/2025-09/Bangladesh%20Third%20Nationally%20Determined%20Contribution%20(NDC%203.0).pdf',
  'https://www.thedailystar.net/news/environment/news/bangladesh-wants-turn-emission-cuts-cash-heres-how-4360886',
];

export const PILOT_PROPOSAL = {
  en: {
    title: 'A pilot for Bangladesh: our proposal',
    intro: 'We propose testing CarbonOS with a few factories and their real bills. No government body has approved, funded or adopted it.',
    proposal: 'Proposal',
    challenge: {
      title: 'The challenge',
      facts: [
        ['49.25%', 'of Bangladesh’s garment exports went to the EU in the 2025–26 financial year, out of $38.70 billion.', 'The Financial Express, 7 July 2026, using Export Promotion Bureau data'],
        ['20.31%', 'is the cut below business as usual that Bangladesh targets for 2035. 6.39 points of it do not depend on outside support.', 'Nationally Determined Contribution 3.0, page 14'],
        ['7 December 2026', 'is when the cabinet approved the draft carbon market framework in principle. It is not final.', 'The Daily Star, 14 December 2026'],
      ],
      checked: 'Sources read on 23 December 2026.',
      source: 'Source',
      gap: 'Reporting on any of this starts with factory data. Much of it is still on paper bills.',
    },
    project: {
      title: 'Example project file',
      fictional: 'Fictional example',
      body: 'We prepare evidence. Only an accredited verifier and a registry can decide whether a project earns credits.',
      name: ['Project', 'Rooftop solar, Shapla Dyeing Unit (fictional)'],
      status: ['Status', 'Awaiting independent verifier'],
      serial: ['Credit serial number', 'None. No credit exists.'],
      amount: ['Emission reduction', 'Not stated. It needs an agreed baseline and a verifier.'],
      stagesTitle: 'Stages',
      stages: [['Evidence collected', 'Done in the example', 'done'], ['Checked by a second person', 'Done in the example', 'done'], ['Independent verifier', 'Waiting. No verifier has been appointed.', 'waiting'], ['Registry decision', 'Not started. No registry is connected.', 'open']],
    },
    plan: {
      title: 'How it could work',
      steps: [['Factories', 'Each factory enters its own bills and approves its own records.'], ['CarbonOS', 'One service calculates, on hosting agreed with the partners. It can be hosted in Bangladesh.'], ['Factory reports', 'Each factory decides who sees its report.'], ['National reporting', 'Only if the government chooses to use it, and factories agree.']],
      optional: 'Optional',
    },
    needs: { title: 'What we ask for', list: ['Three to five factories willing to share real bills', 'A named counterpart who can take decisions', 'An official grid emission factor. We found no published one, so the demonstration uses a made-up value.'] },
    gives: { title: 'What a pilot would produce', list: ['A Scope 1 and 2 inventory for each factory, traceable to its bills', 'A written list of missing data', 'A review of the method by an independent expert, before any figure is published'] },
    links: [['Prepare a pilot request', '/pilot'], ['Open the demonstration workspace', '/platform/esg'], ['What works, and what does not', '/company/trust']],
  },
  bn: {
    title: 'বাংলাদেশের জন্য একটি পাইলট: আমাদের প্রস্তাব',
    intro: 'আমরা কয়েকটি কারখানার আসল বিল দিয়ে CarbonOS পরীক্ষা করার প্রস্তাব দিচ্ছি। কোনো সরকারি সংস্থা এটি অনুমোদন, অর্থায়ন বা গ্রহণ করেনি।',
    proposal: 'প্রস্তাব',
    challenge: {
      title: 'চ্যালেঞ্জ',
      facts: [
        ['49.25%', '2025–26 অর্থবছরে বাংলাদেশের পোশাক রপ্তানির এই অংশ গেছে ইইউতে। মোট রপ্তানি ছিল 3,870 কোটি ডলার।', 'দ্য ফাইন্যান্সিয়াল এক্সপ্রেস, 7 জুলাই 2026, রপ্তানি উন্নয়ন ব্যুরোর তথ্য থেকে'],
        ['20.31%', '2035 সালে স্বাভাবিক ধারার চেয়ে এতটা নিঃসরণ কমানোর লক্ষ্য বাংলাদেশের। এর 6.39 শতাংশ বাইরের সহায়তার ওপর নির্ভর করে না।', 'এনডিসি 3.0, পৃষ্ঠা 14'],
        ['7 ডিসেম্বর 2026', 'এই দিন মন্ত্রিসভা কার্বন বাজার কাঠামোর খসড়া নীতিগতভাবে অনুমোদন করে। এটি এখনো চূড়ান্ত নয়।', 'দ্য ডেইলি স্টার, 14 ডিসেম্বর 2026'],
      ],
      checked: 'উৎসগুলো 23 ডিসেম্বর 2026 তারিখে পড়া হয়েছে।',
      source: 'উৎস',
      gap: 'এসব নিয়ে যেকোনো প্রতিবেদনের শুরু কারখানার তথ্য দিয়ে। তার অনেকটাই এখনো কাগজের বিলে।',
    },
    project: {
      title: 'প্রকল্প ফাইলের উদাহরণ',
      fictional: 'কাল্পনিক উদাহরণ',
      body: 'আমরা প্রমাণ প্রস্তুত করি। প্রকল্প ক্রেডিট পাবে কি না, তা ঠিক করতে পারে শুধু স্বীকৃত যাচাইকারী ও রেজিস্ট্রি।',
      name: ['প্রকল্প', 'ছাদের সৌরবিদ্যুৎ, Shapla Dyeing Unit (কাল্পনিক)'],
      status: ['অবস্থা', 'স্বাধীন যাচাইকারীর অপেক্ষায়'],
      serial: ['ক্রেডিটের সিরিয়াল নম্বর', 'নেই। কোনো ক্রেডিট তৈরি হয়নি।'],
      amount: ['নিঃসরণ হ্রাস', 'বলা হয়নি। এর জন্য সম্মত ভিত্তিরেখা ও একজন যাচাইকারী লাগবে।'],
      stagesTitle: 'ধাপ',
      stages: [['প্রমাণ সংগ্রহ', 'উদাহরণে সম্পন্ন', 'done'], ['দ্বিতীয় একজনের যাচাই', 'উদাহরণে সম্পন্ন', 'done'], ['স্বাধীন যাচাইকারী', 'অপেক্ষমাণ। কোনো যাচাইকারী নিয়োগ হয়নি।', 'waiting'], ['রেজিস্ট্রির সিদ্ধান্ত', 'শুরু হয়নি। কোনো রেজিস্ট্রি যুক্ত নেই।', 'open']],
    },
    plan: {
      title: 'এটি যেভাবে চলতে পারে',
      steps: [['কারখানা', 'প্রতিটি কারখানা নিজের বিল দেয় ও নিজের রেকর্ড অনুমোদন করে।'], ['CarbonOS', 'একটি সেবা হিসাব করে। হোস্টিং কোথায় হবে তা অংশীদারদের সঙ্গে ঠিক হবে। বাংলাদেশেও হোস্ট করা যায়।'], ['কারখানার প্রতিবেদন', 'প্রতিবেদন কে দেখবেন তা কারখানাই ঠিক করে।'], ['জাতীয় প্রতিবেদন', 'শুধু যদি সরকার ব্যবহার করতে চায় এবং কারখানা রাজি হয়।']],
      optional: 'ঐচ্ছিক',
    },
    needs: { title: 'আমরা যা চাই', list: ['আসল বিল দিতে রাজি তিন থেকে পাঁচটি কারখানা', 'সিদ্ধান্ত নিতে পারেন এমন একজন নির্দিষ্ট প্রতিনিধি', 'সরকারি গ্রিড নিঃসরণ ফ্যাক্টর। প্রকাশিত কোনো ফ্যাক্টর আমরা পাইনি, তাই প্রদর্শনীতে একটি কাল্পনিক মান ব্যবহার করা হয়েছে।'] },
    gives: { title: 'পাইলট থেকে যা পাওয়া যাবে', list: ['প্রতিটি কারখানার Scope 1 ও 2 হিসাব, যা বিল পর্যন্ত মেলানো যায়', 'কোন তথ্য নেই তার লিখিত তালিকা', 'কোনো সংখ্যা প্রকাশের আগে একজন স্বাধীন বিশেষজ্ঞের পদ্ধতি পর্যালোচনা'] },
    links: [['পাইলটের অনুরোধ তৈরি করুন', '/pilot'], ['প্রদর্শনী ওয়ার্কস্পেস খুলুন', '/platform/esg'], ['কী কাজ করে, আর কী করে না', '/company/trust']],
  },
};
