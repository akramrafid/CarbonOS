# Glossary of the interface, English and Bangla

For translators, reviewers and developers. One term has one Bangla word everywhere: workspace, public pages, demonstration and reports.
The texts are in `src/content/ui/` and `src/content/marketing/`. `tests/js/uiTexts.test.mjs` checks that both languages have the same keys and placeholders. It does not check style.

**Review status: written by the development team with an AI assistant. A fluent Bangla speaker has not reviewed it. That review is open (owner action 4 of P01).** The column "Ask" marks the words where a reviewer's opinion matters most.

| English | Bangla | Use | Ask |
|---|---|---|---|
| emissions | নিঃসরণ | Never নির্গমন, which earlier texts mixed in | |
| Scope 1, 2, 3 | Scope 1, 2, 3 | The name in the standard, in Latin letters with Latin digits. "By scope" is স্কোপ অনুযায়ী | yes |
| location-based | অবস্থান-ভিত্তিক | Scope 2 | yes |
| market-based | বাজার-ভিত্তিক | Scope 2 | yes |
| emission factor | নিঃসরণ ফ্যাক্টর | Never গুণক | yes |
| reporting period | রিপোর্টিং সময়কাল | Short form সময়কাল. Never পিরিয়ড | |
| base year | ভিত্তি বছর | | |
| facility | স্থাপনা | Any site. কারখানা only where the English says factory | yes |
| organisation | প্রতিষ্ঠান | | |
| legal entity | আইনি প্রতিষ্ঠান | | |
| boundary | সীমানা | Organisational boundary | |
| operational control | পরিচালনাগত নিয়ন্ত্রণ | | yes |
| equity share | মালিকানার অংশ | | |
| activity record | কার্যক্রম রেকর্ড | | |
| ledger | লেজার, কার্বন লেজার | | |
| evidence | প্রমাণ | The section is called এভিডেন্স ভল্ট | yes |
| document | নথি | | |
| utility bill | ইউটিলিটি বিল | | |
| submitted for review | পর্যালোচনার জন্য জমা | | |
| waiting for review | পর্যালোচনার অপেক্ষায় | | |
| approved / rejected | অনুমোদিত / প্রত্যাখ্যাত | | |
| locked | লক করা | A locked period no longer changes | |
| calculation | হিসাব | | |
| report | প্রতিবেদন | Never রিপোর্ট. রিপোর্টিং stays in রিপোর্টিং সময়কাল | yes |
| disclosure | প্রকাশ, প্রকাশনা | | yes |
| uncertainty | অনিশ্চয়তা | | |
| range | সীমা | The 95 % range of a figure | yes |
| not known | জানা নেই | An uncertainty nobody stated. Never 0 | |
| no record, not recorded | রেকর্ড নেই, নথিভুক্ত নয় | Missing data. Never 0 | |
| missing (month) | অনুপস্থিত | | |
| forecast | পূর্বাভাস | Since P05. The view and the act | yes |
| estimate | আনুমানিক মান | A single forecast figure. Never the word for a record | yes |
| unusual record | অস্বাভাবিক রেকর্ড | Never "wrong" or "suspicious" | yes |
| flag | সতর্কতা | A question about one month, proof of nothing | yes |
| measure | ব্যবস্থা | Since P06. Something a factory can do to emit less | yes |
| plan | পরিকল্পনা | A set of measures under limits. Never the word for a record or a report | |
| planning estimate | পরিকল্পনার আনুমানিক মান | Every figure of a plan | yes |
| assumption | অনুমান | A value a person entered, with its source | yes |
| investment, budget | বিনিয়োগ, সর্বোচ্চ বিনিয়োগ | | |
| present value | বর্তমান মূল্য | | yes |
| discount rate | ডিসকাউন্ট হার | | yes |
| cost curve | খরচের রেখা | | yes |
| what if | যদি বদলায় | Cases, not probabilities | yes |
| illustrative | উদাহরণ | Invented for the demonstration | yes |
| assured, assurance | নিশ্চিত, নিশ্চয়তা | Only with a negation: nothing here is assured | yes |
| verifier | যাচাইকারী | An outside, accredited verifier | |
| auditor | নিরীক্ষক | Also the name of a role | |
| contributor, reviewer, administrator | তথ্যদাতা, পর্যালোচক, প্রশাসক | Roles in the demonstration | |
| fictional | কাল্পনিক | Company, bills and grid factor of the demonstration | |
| demonstration | প্রদর্শনী | The short label before a noun is ডেমো (ডেমো ডেটা) | |
| experimental | পরীক্ষামূলক | | |
| withdrawn | প্রত্যাহার করা হয়েছে | | |
| Climate Atlas | ক্লাইমেট অ্যাটলাস | Product name | |
| Climate Copilot | ক্লাইমেট কোপাইলট | Product name | |
| Climate Intelligence | ক্লাইমেট ইন্টেলিজেন্স | Product name | |
| CarbonOS | CarbonOS | Always in Latin letters | |
| carbon project | কার্বন প্রকল্প | A project recorded here is not registered anywhere | yes |
| methodology, method | পদ্ধতি | | yes |
| baseline | ভিত্তিরেখা | | yes |
| additionality | অতিরিক্ততা | Never say that a project "is additional" | yes |
| permanence | স্থায়িত্ব | | yes |
| leakage | অন্যত্র নিঃসরণ | | yes |
| unit (of a registry) | ইউনিট | Not "credit" for anything in CarbonOS | yes |
| retired | রিটায়ার করা | | yes |
| vintage | ভিন্টেজ | | yes |
| registry | রেজিস্ট্রি | | yes |
| validation, verification | ভ্যালিডেশন, ভেরিফিকেশন | Only for the work of an outside body | yes |

## Rules

- **Digits are Latin** (12,290.2; 1 জুল, 2025). Figures must look the same as in the bill, in the export and in the English page. Digits come from the code and not from the browser: browsers disagree for Bangla, and a page was drawn twice for that reason.
- **Units, gases, standards and codes stay in Latin letters**: tCO₂e, kWh, GWP, GRI 305-2, SHA-256.
- **What people typed is not translated**: names of companies and facilities, meter numbers, notes, and the names of requirements in a published standard.
- One text covers one and many in Bangla (3টি রেকর্ড). English has two (`_one`, `_other`).
- Address the reader with আপনি. Say who does something: "অন্য একজন অনুমোদন করেন", not "অনুমোদন করা হবে".
- Do not use words for "certified", "official" or "verified credits" for anything CarbonOS produces.

## Open points for a fluent reviewer

1. Is Scope in Latin letters easier for readers in factories than স্কোপ?
2. Are সীমা (range) and সীমানা (boundary) far enough apart?
3. Is এভিডেন্স ভল্ট understood, or is প্রমাণের ভান্ডার better?
4. Does "নিশ্চিত নয়" carry the meaning of "not assured", or does it read as "not sure"?
5. The names of GRI, IFRS S2 and ESRS requirements are shown in English. Is there an accepted Bangla version?
