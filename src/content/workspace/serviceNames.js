// Names the accounting service sends in English, in Bangla: reporting requirements, metrics and Scope 3 categories.
// The English name stays the service's own. A Bangla reader also sees it below a requirement, because the standard is
// published in English and the Bangla wording is ours, not an official translation. tests/js/serviceNames.test.mjs
// compares the keys with the service's catalogues.

export const REQUIREMENTS_BN = {
  'GRI 2-9': 'পরিচালনা কাঠামো ও গঠন',
  'GRI 205-3': 'দুর্নীতির নিশ্চিত ঘটনা ও নেওয়া ব্যবস্থা',
  'GRI 302-1': 'প্রতিষ্ঠানের ভেতরে জ্বালানি ব্যবহার',
  'GRI 303-3': 'পানি উত্তোলন',
  'GRI 303-4': 'পানি নিষ্কাশন',
  'GRI 305-1': 'প্রত্যক্ষ (Scope 1) গ্রিনহাউস গ্যাস নিঃসরণ',
  'GRI 305-2': 'জ্বালানি থেকে পরোক্ষ (Scope 2) গ্রিনহাউস গ্যাস নিঃসরণ',
  'GRI 305-3': 'অন্যান্য পরোক্ষ (Scope 3) গ্রিনহাউস গ্যাস নিঃসরণ',
  'GRI 306-3': 'উৎপন্ন বর্জ্য',
  'GRI 403-9': 'কর্মস্থলে আঘাত',
  'GRI 404-1': 'প্রতি কর্মীর গড় প্রশিক্ষণ-ঘণ্টা',
  'GRI 405-1': 'পরিচালনা পর্ষদ ও কর্মীদের বৈচিত্র্য',
  'IFRS S2 ¶6': 'জলবায়ু-সংক্রান্ত ঝুঁকি ও সুযোগের তদারকি',
  'IFRS S2 ¶10': 'জলবায়ু-সংক্রান্ত ঝুঁকি ও সুযোগ',
  'IFRS S2 ¶22': 'জলবায়ু পরিবর্তনে টিকে থাকার সক্ষমতা',
  'IFRS S2 ¶25': 'ঝুঁকি ব্যবস্থাপনার প্রক্রিয়া',
  'IFRS S2 ¶29(a)(i)(1)': 'মোট Scope 1 গ্রিনহাউস গ্যাস নিঃসরণ',
  'IFRS S2 ¶29(a)(i)(2)': 'মোট Scope 2 গ্রিনহাউস গ্যাস নিঃসরণ (অবস্থান-ভিত্তিক)',
  'IFRS S2 ¶29(a)(v)': 'Scope 2-এর পেছনের চুক্তি ও সনদ',
  'IFRS S2 ¶29(a)(i)(3)': 'মোট Scope 3 গ্রিনহাউস গ্যাস নিঃসরণ',
  'IFRS S2 ¶29(a)(iii)': 'গ্রিনহাউস গ্যাস নিঃসরণ পরিমাপের পদ্ধতি',
  'IFRS S2 ¶33': 'জলবায়ু-সংক্রান্ত লক্ষ্যমাত্রা',
  'ESRS 2 IRO-1': 'দ্বৈত গুরুত্ব নির্ণয় (প্রভাব ও আর্থিক)',
  'ESRS E1-5': 'জ্বালানি ব্যবহার ও উৎসের মিশ্রণ',
  'ESRS E1-6': 'Scope 1, 2, 3 ও মোট গ্রিনহাউস গ্যাস নিঃসরণ',
  'ESRS E2-4': 'বায়ু, পানি ও মাটির দূষণ',
  'ESRS E3-4': 'পানি ব্যবহার ও সামুদ্রিক সম্পদ',
  'ESRS E4-5': 'জীববৈচিত্র্য ও বন উজাড়ের প্রভাবের পরিমাপ',
  'ESRS E5-5': 'সম্পদের বহির্গমন ও বর্জ্য',
  'ESRS S1-14': 'নিজস্ব কর্মীদের স্বাস্থ্য ও নিরাপত্তার পরিমাপ',
  'ESRS S2-1': 'মূল্যশৃঙ্খলের কর্মী',
  'ESRS S3-1': 'প্রভাবিত জনগোষ্ঠী',
  'ESRS S4-1': 'ভোক্তা ও শেষ ব্যবহারকারী',
  'ESRS G1-4': 'দুর্নীতি বা ঘুষের ঘটনা',
  'TNFD-LEAP-L': 'প্রকৃতির সঙ্গে সংযোগ ও অগ্রাধিকারপ্রাপ্ত বাস্তুতন্ত্র চিহ্নিত করা (EUDR/OSM)',
  'TNFD-LEAP-E': 'নির্ভরতা ও প্রভাব মূল্যায়ন (পানি, জমি, বন উজাড়)',
  'TNFD-LEAP-A': 'প্রকৃতি-সংক্রান্ত ভৌত ও রূপান্তরজনিত ঝুঁকি নির্ণয়',
  'TNFD-LEAP-P': 'প্রকৃতি-সংক্রান্ত লক্ষ্য ও স্থাপনা-ভিত্তিক যাচাইয়ের প্রকাশনা প্রস্তুত করা',
};

export const METRICS_BN = {
  water_withdrawal: 'পানি উত্তোলন', water_discharge: 'পানি নিষ্কাশন', waste_generated: 'উৎপন্ন বর্জ্য',
  employees_headcount: 'সময়কালের শেষে কর্মীসংখ্যা', new_hires: 'নতুন নিয়োগ', employee_departures: 'চাকরি ছেড়ে যাওয়া কর্মী',
  training_hours: 'দেওয়া প্রশিক্ষণ-ঘণ্টা', hours_worked: 'কর্মঘণ্টা', recordable_injuries: 'লিপিবদ্ধযোগ্য কর্মস্থলের আঘাত', lost_time_injuries: 'কর্মদিবস নষ্ট হওয়া আঘাত',
  work_related_fatalities: 'কর্মস্থলে মৃত্যু', grievances_received: 'পাওয়া অভিযোগ', board_members: 'পর্ষদ সদস্য', board_meetings: 'অনুষ্ঠিত পর্ষদ সভা',
  ethics_training_completion: 'নৈতিকতা প্রশিক্ষণ শেষ করা কর্মী', anti_bribery_policy: 'ঘুষবিরোধী নীতি আছে কি না', confirmed_corruption_incidents: 'দুর্নীতির নিশ্চিত ঘটনা',
};

export const CATEGORIES_BN = {
  cat_1_purchased_goods: 'শ্রেণি ১: কেনা পণ্য ও সেবা', cat_2_capital_goods: 'শ্রেণি ২: মূলধনি পণ্য',
  cat_3_fuel_energy_related: 'শ্রেণি ৩: জ্বালানি-সংক্রান্ত কার্যক্রম (Scope 1 বা 2-এ নেই)',
  cat_4_upstream_transport: 'শ্রেণি ৪: সরবরাহ পর্যায়ের পরিবহন ও বিতরণ', cat_5_waste_generated: 'শ্রেণি ৫: কার্যক্রমে উৎপন্ন বর্জ্য',
  cat_6_business_travel: 'শ্রেণি ৬: ব্যবসায়িক ভ্রমণ', cat_7_employee_commuting: 'শ্রেণি ৭: কর্মীদের যাতায়াত',
  cat_8_upstream_leased_assets: 'শ্রেণি ৮: ভাড়া নেওয়া সম্পদ', cat_9_downstream_transport: 'শ্রেণি ৯: বিক্রির পরের পরিবহন ও বিতরণ',
  cat_10_processing_sold_products: 'শ্রেণি ১০: বিক্রি করা পণ্যের প্রক্রিয়াকরণ', cat_11_use_sold_products: 'শ্রেণি ১১: বিক্রি করা পণ্যের ব্যবহার',
  cat_12_eol_sold_products: 'শ্রেণি ১২: ব্যবহার শেষে বিক্রি করা পণ্যের ব্যবস্থাপনা', cat_13_downstream_leased_assets: 'শ্রেণি ১৩: ভাড়া দেওয়া সম্পদ',
  cat_14_franchises: 'শ্রেণি ১৪: ফ্র্যাঞ্চাইজি', cat_15_investments: 'শ্রেণি ১৫: বিনিয়োগ',
};

/** The Bangla name in Bangla, else the service's own. */
export const serviceName = (names, key, english, language) => (language === 'bn' && names[key]) || english || key;
