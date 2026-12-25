// Asking the service for a plan whenever the inputs change. An answer belongs to exactly the inputs it was asked with:
// a late answer to earlier inputs is dropped, and `fresh` is false until the answer to the present ones is there.
import { useEffect, useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { API } from './studioModel';

function useAnswer(path, inputs, wait, enabled = true) {
  const [answer, setAnswer] = useState({ inputs: null, result: null, error: null, before: null });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!enabled) return undefined;
    let live = true;
    const timer = setTimeout(async () => {
      try {
        const result = await esgSend('POST', `${API}/${path}`, inputs);
        if (live) setAnswer((a) => ({ inputs, result, error: null, before: a.result?.portfolio?.measures || null }));
      } catch (error) {
        if (live) setAnswer({ inputs, result: null, error, before: null });
      }
    }, wait);
    return () => { live = false; clearTimeout(timer); };
  }, [path, inputs, wait, enabled, attempt]);
  return { ...answer, fresh: answer.inputs === inputs, retry: () => setAttempt((n) => n + 1) };
}

/** While a control moves, one question every 150 ms at most; the budget curve answers in between. */
export const usePlan = (inputs) => useAnswer('calculate', inputs, 150);
export const useSensitivity = (inputs, enabled) => useAnswer('sensitivity', inputs, 600, enabled);
