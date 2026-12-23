import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import { WORKSPACE_I18N, mergeTranslations } from './content/workspace/workspaceI18n.js';
import { LANGUAGE_COOKIE, normalizeLanguage, readLanguageCookie } from './lib/language.js';

const resources = {
  en: {
    translation: {
      nav: {
        platform: 'Platform',
        demo: 'Demo',
        solutions: 'Solutions',
        methodology: 'Methodology',
        trust: 'Trust',
        howItWorks: 'How it works',
        technology: 'Technology',
        signIn: 'Open workspace',
        signInWorkspace: 'Open workspace',
        requestPilot: 'Request a pilot',
        menuPrimary: 'Primary',
        menuModules: 'Platform and modules',
        carbonLedger: 'Carbon ledger',
        esgIntake: 'Bills and evidence',
        reports: 'Reports and periods',
        biomassHeatmap: 'Climate Atlas',
        cropCheck: 'Crop leaf check',
        searchPlaceholder: 'Search pages and actions (Ctrl+K)',
        commandPalette: 'Command palette',
        noResults: 'No results found',
        collapseSidebar: 'Collapse sidebar (Ctrl+B)',
        expandSidebar: 'Expand sidebar (Ctrl+B)',
        architectureLabel: 'CarbonOS platform',
        platformOverview: 'Platform overview',
        coreWorkspace: 'Carbon accounting',
        fieldAndSystem: 'Land, field and method',
        industrySolutions: 'Industry solutions',
        trustStrip: 'Exact decimal arithmetic · Human-reviewed evidence · Every figure traceable to its record',
        descCarbonLedger: 'Scope 1, 2 and 3 records, with the formula behind each figure.',
        descEsgIntake: 'Read a utility bill, check each value against the page, then approve it.',
        descReports: 'Lock a period with a second person and export the same report again later.',
        descBiomassHeatmap: 'Experimental forest map. Estimates only, never credits.',
        descCropCheck: 'Experimental photo check that runs on the phone.',
        descHowItWorks: 'From a utility bill to a locked report, step by step.',
        descTechnology: 'How figures are calculated, stored and checked.',
      },
      // Names read aloud by screen readers, and the theme choices.
      a11y: {
        dashboardNav: 'Dashboard navigation',
        skip: 'Skip to main content',
        navigatedTo: 'Page opened: {{page}}',
        mobileMenu: 'Menu',
        closeMenu: 'Close menu',
        mobileBottom: 'Mobile Bottom Navigation',
        breadcrumb: 'Breadcrumb',
        loadingPage: 'Page loading',
        loadingWorkspace: 'Loading workspace view',
        clearQuery: 'Clear query',
        navResults: 'Navigation results',
        closeDrawer: 'Close drawer',
        clearSearch: 'Clear search',
        activeFilters: 'Active filters',
        pagination: 'Table pagination',
        sections: 'Workspace sections',
        themeMode: 'Color theme mode',
        light: 'Light',
        dark: 'Dark',
        system: 'System',
        theme: '{{name}} theme',
        dismiss: 'Dismiss notification',
        closeNote: 'Close notification',
        notifications: 'Notifications',
        workspaceFooter: 'Workspace footer',
        siteFooter: 'Site footer',
        footerNav: 'Footer navigation',
        mobileFooterNav: 'Mobile footer navigation',
        closeModal: 'Close modal',
        primaryNav: 'Primary navigation',
        mobileNav: 'Mobile navigation menu',
        closeNav: 'Close navigation menu',
      },
      footer: {
        ctaBadge: 'CARBON ACCOUNTING FOR BANGLADESH',
        ctaTitle: 'See a factory’s emissions, from bill to report',
        ctaSubtext: 'The demo workspace uses a fictional textile company. Every total comes from the same calculation service a real company would use.',
        ctaButton: 'Open the demo workspace',
        mission: 'Evidence-linked carbon accounting for industry in Bangladesh. A working prototype; not externally assured.',
        copyrightEntity: 'CarbonOS',
        rights: 'All rights reserved.',
        backToTop: 'Back to top',
        switchLanguage: 'Switch language',
        toggleTheme: 'Toggle theme',
        lightMode: 'Light',
        darkMode: 'Dark',
        columns: { platform: 'Platform', resources: 'Resources', company: 'Company', legal: 'Legal' },
        links: {
          esgWorkspace: 'Carbon ledger',
          carbonMonitoring: 'Climate Atlas (experimental)',
          cropCheck: 'Crop leaf check (experimental)',
          capabilities: 'What works and what does not',
          solutions: 'Solutions',
          howItWorks: 'How it works',
          technology: 'Technology',
          frameworkDocs: 'Methods and standards',
          apiDocs: 'Developer API docs',
          pilotProposal: 'Bangladesh pilot proposal',
          sectorMethodologies: 'Sector background',
          trust: 'Trust and data',
          about: 'About CarbonOS',
          pilot: 'Request a pilot',
          careers: 'Careers',
          privacy: 'How data is handled',
          terms: 'Terms and service status',
        },
      },
    },
  },
  bn: {
    translation: {
      nav: {
        platform: 'প্ল্যাটফর্ম',
        demo: 'ডেমো',
        solutions: 'সমাধান',
        methodology: 'পদ্ধতি',
        trust: 'আস্থা',
        howItWorks: 'কীভাবে কাজ করে',
        technology: 'প্রযুক্তি',
        signIn: 'ওয়ার্কস্পেস খুলুন',
        signInWorkspace: 'ওয়ার্কস্পেস খুলুন',
        requestPilot: 'পাইলটের অনুরোধ',
        menuPrimary: 'প্রধান',
        menuModules: 'প্ল্যাটফর্ম ও মডিউল',
        carbonLedger: 'কার্বন লেজার',
        esgIntake: 'বিল ও প্রমাণপত্র',
        reports: 'প্রতিবেদন ও সময়কাল',
        biomassHeatmap: 'ক্লাইমেট অ্যাটলাস',
        cropCheck: 'ফসলের পাতা পরীক্ষা',
        searchPlaceholder: 'পাতা ও কাজ খুঁজুন (Ctrl+K)',
        commandPalette: 'কমান্ড প্যালেট',
        noResults: 'কিছু পাওয়া যায়নি',
        collapseSidebar: 'সাইডবার ছোট করুন (Ctrl+B)',
        expandSidebar: 'সাইডবার বড় করুন (Ctrl+B)',
        architectureLabel: 'CarbonOS প্ল্যাটফর্ম',
        platformOverview: 'প্ল্যাটফর্ম পরিচিতি',
        coreWorkspace: 'কার্বন হিসাব',
        fieldAndSystem: 'ভূমি, মাঠ ও পদ্ধতি',
        industrySolutions: 'খাতভিত্তিক সমাধান',
        trustStrip: 'নির্ভুল দশমিক গণনা · মানুষের পর্যালোচিত প্রমাণ · প্রতিটি সংখ্যার উৎস রেকর্ড দেখা যায়',
        descCarbonLedger: 'স্কোপ ১, ২ ও ৩ রেকর্ড, সঙ্গে প্রতিটি সংখ্যার সূত্র।',
        descEsgIntake: 'বিল পড়া, পাতার সঙ্গে প্রতিটি মান মেলানো, তারপর অনুমোদন।',
        descReports: 'দ্বিতীয় একজনকে নিয়ে সময়কাল লক করুন, পরে একই প্রতিবেদন আবার নিন।',
        descBiomassHeatmap: 'পরীক্ষামূলক বন মানচিত্র। শুধু অনুমান, কখনো ক্রেডিট নয়।',
        descCropCheck: 'পরীক্ষামূলক ছবি পরীক্ষা, ফোনেই চলে।',
        descHowItWorks: 'ইউটিলিটি বিল থেকে লক করা প্রতিবেদন, ধাপে ধাপে।',
        descTechnology: 'সংখ্যা কীভাবে গণনা, সংরক্ষণ ও যাচাই করা হয়।',
      },
      // Names read aloud by screen readers, and the theme choices.
      a11y: {
        dashboardNav: 'ড্যাশবোর্ড নেভিগেশন',
        skip: 'মূল লেখায় যান',
        navigatedTo: 'পাতা খোলা হয়েছে: {{page}}',
        mobileMenu: 'মেনু',
        closeMenu: 'মেনু বন্ধ করুন',
        mobileBottom: 'নিচের নেভিগেশন',
        breadcrumb: 'আপনি কোথায় আছেন',
        loadingPage: 'পাতা লোড হচ্ছে',
        loadingWorkspace: 'ওয়ার্কস্পেস লোড হচ্ছে',
        clearQuery: 'লেখা মুছুন',
        navResults: 'খোঁজার ফল',
        closeDrawer: 'প্যানেল বন্ধ করুন',
        clearSearch: 'খোঁজা মুছুন',
        activeFilters: 'চালু ফিল্টার',
        pagination: 'টেবিলের পাতা',
        sections: 'ওয়ার্কস্পেসের অংশ',
        themeMode: 'রঙের থিম',
        light: 'হালকা',
        dark: 'গাঢ়',
        system: 'ডিভাইসের মতো',
        theme: '{{name}} থিম',
        dismiss: 'বার্তা সরান',
        closeNote: 'বার্তা বন্ধ করুন',
        notifications: 'বার্তা',
        workspaceFooter: 'ওয়ার্কস্পেসের ফুটার',
        siteFooter: 'সাইটের ফুটার',
        footerNav: 'ফুটার নেভিগেশন',
        mobileFooterNav: 'মোবাইল ফুটার নেভিগেশন',
        closeModal: 'বন্ধ করুন',
        primaryNav: 'প্রধান নেভিগেশন',
        mobileNav: 'মোবাইল নেভিগেশন মেনু',
        closeNav: 'নেভিগেশন মেনু বন্ধ করুন',
      },
      footer: {
        ctaBadge: 'বাংলাদেশের জন্য কার্বন হিসাব',
        ctaTitle: 'বিল থেকে প্রতিবেদন: একটি কারখানার নিঃসরণ দেখুন',
        ctaSubtext: 'ডেমো ওয়ার্কস্পেসে একটি কাল্পনিক টেক্সটাইল কোম্পানি আছে। প্রতিটি মোট আসে একই হিসাব সেবা থেকে, যা আসল কোম্পানিও ব্যবহার করবে।',
        ctaButton: 'ডেমো ওয়ার্কস্পেস খুলুন',
        mission: 'বাংলাদেশের শিল্পের জন্য প্রমাণভিত্তিক কার্বন হিসাব। কার্যকর প্রোটোটাইপ; বাইরের কেউ নিশ্চিত করেনি।',
        copyrightEntity: 'CarbonOS',
        rights: 'সর্বস্বত্ব সংরক্ষিত।',
        backToTop: 'উপরে ফিরুন',
        switchLanguage: 'ভাষা বদলান',
        toggleTheme: 'থিম বদলান',
        lightMode: 'হালকা',
        darkMode: 'গাঢ়',
        columns: { platform: 'প্ল্যাটফর্ম', resources: 'তথ্যভান্ডার', company: 'প্রতিষ্ঠান', legal: 'আইনি' },
        links: {
          esgWorkspace: 'কার্বন লেজার',
          carbonMonitoring: 'ক্লাইমেট অ্যাটলাস (পরীক্ষামূলক)',
          cropCheck: 'ফসলের পাতা পরীক্ষা (পরীক্ষামূলক)',
          capabilities: 'কী কাজ করে আর কী করে না',
          solutions: 'সমাধান',
          howItWorks: 'কীভাবে কাজ করে',
          technology: 'প্রযুক্তি',
          frameworkDocs: 'পদ্ধতি ও মানদণ্ড',
          apiDocs: 'ডেভেলপার এপিআই নথি',
          pilotProposal: 'বাংলাদেশ পাইলটের প্রস্তাব',
          sectorMethodologies: 'খাতভিত্তিক তথ্য',
          trust: 'আস্থা ও তথ্য',
          about: 'CarbonOS সম্পর্কে',
          pilot: 'পাইলটের অনুরোধ',
          careers: 'ক্যারিয়ার',
          privacy: 'তথ্য কীভাবে রাখা হয়',
          terms: 'শর্ত ও সেবার অবস্থা',
        },
      },
    },
  },
};

// Workspace shell text lives in its own module; merge it (its keys win) before start-up.
mergeTranslations(resources.en.translation, WORKSPACE_I18N.en);
mergeTranslations(resources.bn.translation, WORKSPACE_I18N.bn);

if (!i18n.isInitialized) {
  i18n.use(initReactI18next).init({
    resources,
    lng: 'en',
    fallbackLng: 'en',
    initAsync: false, // resources are in the bundle, so the first render already has them
    interpolation: { escapeValue: false }, // React escapes
  });
  // Remember the choice for the server, which renders the next page in it, and keep <html lang> in step.
  i18n.on('languageChanged', (lng) => {
    if (typeof document === 'undefined') return;
    const language = normalizeLanguage(lng);
    document.documentElement.lang = language;
    document.cookie = `${LANGUAGE_COOKIE}=${language}; path=/; max-age=31536000; SameSite=Lax`;
  });
  // A page that the browser kept (Back, Forward) or another tab may still be in the language chosen before.
  if (typeof window !== 'undefined') {
    const followChoice = () => {
      const chosen = readLanguageCookie(document.cookie);
      if (document.visibilityState === 'visible' && chosen && chosen !== i18n.language) i18n.changeLanguage(chosen);
    };
    window.addEventListener('pageshow', followChoice);
    document.addEventListener('visibilitychange', followChoice);
  }
}

/** One instance per request on the server (requests in different languages overlap); the shared one in the browser. */
export function i18nFor(language) {
  if (typeof window === 'undefined') return i18n.cloneInstance({ lng: language });
  if (i18n.language !== language) i18n.changeLanguage(language);
  return i18n;
}

export default i18n;
