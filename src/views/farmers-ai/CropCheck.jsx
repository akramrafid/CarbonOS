'use client';

import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { PageHeader } from '../../components/ui/PageHeader';
import { classifyLeaf } from '../../lib/onnxRunner';
import { CROPS, suggestion } from './crops';

const TEXT = {
  en: {
    title: 'Check a crop leaf',
    intro: 'Choose the crop, then take a clear photo of one leaf in daylight. The photo stays on this phone.',
    crop: 'Crop', photo: 'Take or choose a photo', another: 'Check another photo', alt: 'Your photo',
    size: 'The first check of each crop downloads about 44 MB.',
    busy: 'Checking the photo…', error: 'The check could not run. Connect to the internet for the first use, then try again.',
    result: 'This may be', none: 'Not identified', noneBody: 'The photo does not clearly match a disease this tool knows. Another photo will not make the answer certain.',
    healthy: 'No sign of the diseases this tool knows. That does not mean the plant is healthy.',
    rice: 'The rice check has no “healthy” answer, so a healthy leaf can be given a disease name.',
    next: 'Before you spray or buy anything, show the plant to your local agricultural extension officer (DAE).',
  },
  bn: {
    title: 'ফসলের পাতা পরীক্ষা',
    intro: 'ফসল বেছে নিন, তারপর দিনের আলোয় একটি পাতার পরিষ্কার ছবি তুলুন। ছবিটি এই ফোনেই থাকে।',
    crop: 'ফসল', photo: 'ছবি তুলুন বা বেছে নিন', another: 'আরেকটি ছবি পরীক্ষা করুন', alt: 'আপনার ছবি',
    size: 'প্রতিটি ফসলের প্রথম পরীক্ষায় প্রায় 44 এমবি ডাউনলোড হয়।',
    busy: 'ছবি পরীক্ষা হচ্ছে…', error: 'পরীক্ষা চালানো যায়নি। প্রথমবারের জন্য ইন্টারনেট চালু করে আবার চেষ্টা করুন।',
    result: 'এটি হতে পারে', none: 'শনাক্ত হয়নি', noneBody: 'এই টুলের জানা কোনো রোগের সঙ্গে ছবিটি স্পষ্টভাবে মেলে না। আরেকটি ছবি দিলেও উত্তর নিশ্চিত হবে না।',
    healthy: 'এই টুলের জানা রোগের লক্ষণ নেই। তার মানে গাছ সুস্থ, এমন নয়।',
    rice: 'ধানের পরীক্ষায় “সুস্থ” উত্তর নেই, তাই সুস্থ পাতাকেও রোগের নাম দেওয়া হতে পারে।',
    next: 'কিছু স্প্রে করা বা কেনার আগে গাছটি আপনার এলাকার কৃষি সম্প্রসারণ কর্মকর্তাকে (ডিএই) দেখান।',
  },
};

export default function CropCheck() {
  const { i18n } = useTranslation();
  const lang = i18n.language?.startsWith('bn') ? 'bn' : 'en';
  const text = TEXT[lang];
  const [cropId, setCropId] = useState('rice');
  const [photo, setPhoto] = useState(null);
  const [state, setState] = useState({ status: 'idle' });
  const crop = CROPS.find((c) => c.id === cropId);

  useEffect(() => () => { if (photo) URL.revokeObjectURL(photo); }, [photo]);

  const check = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file) return;
    setPhoto(URL.createObjectURL(file));
    setState({ status: 'busy' });
    try {
      const scores = await classifyLeaf(crop.id, await createImageBitmap(file));
      setState({ status: 'done', crop, found: suggestion(crop, scores) });
    } catch (err) {
      console.warn('Leaf check failed:', err?.message);
      setState({ status: 'error' });
    }
  };

  const { status, found } = state;
  return (
    <div className="mx-auto w-full max-w-xl py-4">
      <PageHeader title={text.title} description={text.intro} />

      <label className="mt-6 block text-base font-semibold text-fg-primary" htmlFor="crop">{text.crop}</label>
      <select id="crop" value={cropId} disabled={status === 'busy'} onChange={(e) => { setCropId(e.target.value); setState({ status: 'idle' }); }}
        className="mt-2 min-h-[48px] w-full rounded-control border border-border-strong bg-bg-surface px-3 text-base text-fg-primary focus-ring-standard">
        {CROPS.map((c) => <option key={c.id} value={c.id}>{c[lang]}</option>)}
      </select>

      <label className={`mt-4 flex min-h-[56px] items-center justify-center rounded-control bg-accent px-4 text-lg font-semibold text-fg-inverse focus-within:outline focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-accent ${status === 'busy' ? 'opacity-60' : 'cursor-pointer'}`}>
        {photo ? text.another : text.photo}
        <input type="file" accept="image/*" capture="environment" className="sr-only" disabled={status === 'busy'} onChange={check} />
      </label>
      <p className="mt-2 text-ui text-fg-secondary">{text.size}</p>

      {photo && <img src={photo} alt={text.alt} className="mt-6 aspect-video w-full rounded-control bg-bg-muted object-contain" />}
      <div role="status" aria-live="polite" className="mt-4" data-crop-result={status === 'done' ? (found ? 'suggestion' : 'not-identified') : status}>
        {status === 'busy' && <p className="text-base text-fg-secondary">{text.busy}</p>}
        {status === 'error' && <p className="text-base text-status-danger">{text.error}</p>}
        {status === 'done' && (
          <>
            {found && !found.healthy && <p className="text-ui text-fg-secondary">{text.result}</p>}
            <p className="text-2xl font-bold text-fg-primary">{found ? found[lang] : text.none}</p>
            <p className="mt-2 text-base leading-relaxed text-fg-secondary">
              {!found ? text.noneBody : found.healthy ? text.healthy : ''} {found && state.crop.id === 'rice' ? text.rice : ''}
            </p>
            <p className="mt-3 border-l-4 border-status-warning pl-3 text-base font-semibold leading-relaxed text-fg-primary">{text.next}</p>
          </>
        )}
      </div>
    </div>
  );
}
