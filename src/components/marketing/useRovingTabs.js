'use client';

import { useCallback, useRef, useState } from 'react';

const HORIZONTAL = {
  ArrowRight: (i) => i + 1,
  ArrowLeft: (i) => i - 1,
  Home: () => 0,
  End: (_, count) => count - 1,
};
const BOTH = { ...HORIZONTAL, ArrowDown: (i) => i + 1, ArrowUp: (i) => i - 1 };

/**
 * WAI-ARIA tabs with automatic activation: one tab in the tab order, arrow keys move and select (wrapping),
 * Home/End jump. `tabRef(i)` registers each tab element; `onKeyDown` goes on the tablist.
 * orientation 'horizontal' leaves Up/Down to page scrolling; 'both' is for a list that is vertical on some layouts.
 */
export function useRovingTabs(count, { initial = 0, orientation = 'horizontal' } = {}) {
  const moves = orientation === 'both' ? BOTH : HORIZONTAL;
  const [index, setIndex] = useState(initial);
  const refs = useRef([]);

  const select = useCallback(
    (next, { focus = false } = {}) => {
      const bounded = ((next % count) + count) % count;
      setIndex(bounded);
      if (focus) refs.current[bounded]?.focus();
    },
    [count],
  );

  const onKeyDown = (event) => {
    const move = moves[event.key];
    if (!move) return;
    event.preventDefault();
    select(move(index, count), { focus: true });
  };

  const tabRef = (i) => (el) => {
    refs.current[i] = el;
  };

  return { index, select, onKeyDown, tabRef };
}
