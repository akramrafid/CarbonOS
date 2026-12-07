'use client';

import React from 'react';
import { m, useReducedMotion } from 'framer-motion';
import Home from '../views/Home';
import { EASINGS } from '../lib/motion';

export default function HomePage() {
  const prefersReduced = useReducedMotion();
  return (
    <m.div
      initial={prefersReduced ? false : { opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={prefersReduced ? { opacity: 0 } : { opacity: 0, y: -6 }}
      transition={EASINGS.routeExit ? { duration: 0.22, ease: [0.22, 1, 0.36, 1] } : { duration: 0.22 }}
    >
      <Home />
    </m.div>
  );
}
