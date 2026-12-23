import React, { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { subscribeRouteLoading } from '../../lib/routePrefetch';

const SHOW_AFTER_MS = 150; // a quick change of page never flashes a bar

/** A slim bar at the top while the code of the next page is downloading. */
export function TopProgressBar() {
  const { t } = useTranslation();
  const [chunkBusy, setChunkBusy] = useState(false);
  const [visible, setVisible] = useState(false);
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    return subscribeRouteLoading(setChunkBusy);
  }, []);

  const active = chunkBusy;

  useEffect(() => {
    let delayTimer = null;
    let stepTimer = null;

    if (active) {
      delayTimer = setTimeout(() => {
        setVisible(true);
        setProgress(35);
        stepTimer = setInterval(() => {
          setProgress((prev) => (prev < 88 ? prev + Math.max(2, (90 - prev) * 0.18) : prev));
        }, 120);
      }, SHOW_AFTER_MS);
    } else if (visible) {
      setProgress(100);
      delayTimer = setTimeout(() => {
        setVisible(false);
        setProgress(0);
      }, 160);
    } else {
      setProgress(0);
    }

    return () => {
      if (delayTimer) clearTimeout(delayTimer);
      if (stepTimer) clearInterval(stepTimer);
    };
  }, [active, visible]);

  if (!visible) return null;

  return (
    <div
      role="progressbar"
      aria-label={t('a11y.loadingPage')}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(progress)}
      className="fixed top-0 left-0 right-0 h-0.5 z-[9999] pointer-events-none overflow-hidden bg-transparent"
    >
      <div
        className="h-full w-full origin-left bg-accent transition-transform duration-150 ease-out motion-reduce:transition-none"
        style={{ transform: `scaleX(${Math.max(0, Math.min(100, progress)) / 100})` }}
      />
    </div>
  );
}

export default TopProgressBar;

