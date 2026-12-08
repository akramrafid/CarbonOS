'use client';

import { useCallback, useRef, useState } from 'react';

const MOVES = {
  ArrowRight: (i) => i + 1,
  ArrowDown: (i) => i + 1,
  ArrowLeft: (i) => i - 1,
  ArrowUp: (i) => i - 1,
  Home: () => 0,
  End: (_, count) => count - 1,
};

/**
 * WAI-ARIA tabs with automatic activation: one tab in the tab order, arrow keys move and select (wrapping),
 * Home/End jump. `tabRef(i)` registers each tab element; `onKeyDown` goes on the tablist.
 */
export function useRovingTabs(count, initial = 0) {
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
    const move = MOVES[event.key];
    if (!move) return;
    event.preventDefault();
    select(move(index, count), { focus: true });
  };

  const tabRef = (i) => (el) => {
    refs.current[i] = el;
  };

  return { index, select, onKeyDown, tabRef };
}
