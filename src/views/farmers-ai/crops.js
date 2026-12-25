// Crops with an on-device model in public/models. Labels are in the order of each model's output classes.
export const MIN_CONFIDENCE = 0.55; // same limit as the server (inference/main.py)

const HEALTHY = ['No disease sign found', 'রোগের লক্ষণ পাওয়া যায়নি'];

export const CROPS = [
  { id: 'rice', en: 'Rice', bn: 'ধান', labels: [['Bacterial blight', 'পাতা ধসা (ব্যাকটেরিয়াল ব্লাইট)'], ['Blast', 'ব্লাস্ট রোগ'], ['Brown spot', 'বাদামি দাগ'], ['Tungro', 'টুংরো রোগ']] },
  { id: 'potato', en: 'Potato', bn: 'আলু', labels: [['Early blight', 'আগাম ধসা'], HEALTHY, ['Late blight', 'নাবি ধসা']] },
  { id: 'tomato', en: 'Tomato', bn: 'টমেটো', labels: [['Bacterial spot', 'ব্যাকটেরিয়াজনিত দাগ'], ['Early blight', 'আগাম ধসা'], HEALTHY, ['Late blight', 'নাবি ধসা'], ['Leaf mould', 'লিফ মোল্ড'], ['Septoria leaf spot', 'সেপ্টোরিয়া দাগ'], ['Spider mites', 'মাকড়'], ['Target spot', 'টার্গেট স্পট'], ['Mosaic virus', 'মোজাইক ভাইরাস'], ['Yellow leaf curl virus', 'হলুদ পাতা কোঁকড়ানো ভাইরাস']] },
  { id: 'maize', en: 'Maize', bn: 'ভুট্টা', labels: [['Grey leaf spot', 'ধূসর পাতার দাগ'], ['Common rust', 'মরিচা রোগ'], HEALTHY, ['Northern leaf blight', 'নর্দার্ন লিফ ব্লাইট']] },
  { id: 'mango', en: 'Mango', bn: 'আম', labels: [['Anthracnose', 'অ্যানথ্রাকনোজ'], ['Bacterial canker', 'ব্যাকটেরিয়াল ক্যানকার'], ['Cutting weevil', 'পাতা কাটা উইভিল'], ['Die-back', 'ডাল শুকানো'], ['Gall midge', 'গল মিজ পোকা'], HEALTHY, ['Powdery mildew', 'পাউডারি মিলডিউ'], ['Sooty mould', 'ঝুল রোগ']] },
  { id: 'jackfruit', en: 'Jackfruit', bn: 'কাঁঠাল', labels: [['Algal leaf spot', 'শৈবালজনিত দাগ'], ['Black spot', 'কালো দাগ'], HEALTHY] },
  { id: 'guava', en: 'Guava', bn: 'পেয়ারা', labels: [['Canker', 'ক্যানকার'], ['Dot', 'দাগ রোগ'], HEALTHY, ['Mummification', 'ফল শুকিয়ে যাওয়া'], ['Rust', 'মরিচা রোগ']] },
  { id: 'citrus', en: 'Citrus', bn: 'লেবুজাতীয়', labels: [['Citrus canker', 'সাইট্রাস ক্যানকার'], ['Nutrient deficiency', 'পুষ্টির অভাব'], HEALTHY, ['More than one disease', 'একাধিক রোগ'], HEALTHY] },
];

/** The label to show for a model output, or null when it is too uncertain to name anything. */
export function suggestion(crop, scores) {
  const max = Math.max(...scores);
  const exps = scores.map((s) => Math.exp(s - max));
  const total = exps.reduce((a, b) => a + b, 0);
  const best = exps.indexOf(Math.max(...exps));
  const label = crop.labels[best];
  return label && scores.length === crop.labels.length && exps[best] / total >= MIN_CONFIDENCE
    ? { en: label[0], bn: label[1], healthy: label === HEALTHY }
    : null;
}
