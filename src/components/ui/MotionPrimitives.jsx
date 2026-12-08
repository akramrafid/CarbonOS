'use client';

import React from 'react';
import { m, AnimatePresence, useReducedMotion } from 'framer-motion';
import {
  createContainerVariants,
  createItemVariants,
  createMotionPreset,
} from '../../lib/motion';

/**
 * Hydration-safe animated surface container.
 * Uses GPU-composited transform/opacity only and collapses to fade-only under prefers-reduced-motion.
 */
export function MotionSurface({
  preset = 'tabTransition',
  className = '',
  children,
  ...rest
}) {
  const reduced = Boolean(useReducedMotion());
  const variants = createMotionPreset(preset, { reducedMotion: reduced });

  return (
    <m.div
      initial={variants.initial}
      animate={variants.animate}
      exit={variants.exit}
      className={className}
      {...rest}
    >
      {children}
    </m.div>
  );
}

/**
 * Bounded stagger group (<= 50ms per item, capped at 8 items).
 * Never wrap ordinary dense accounting table rows in continuous stagger animations.
 */
export function MotionStaggerGroup({
  staggerDelay = 0.04,
  className = '',
  children,
  ...rest
}) {
  const variants = createContainerVariants(staggerDelay);
  return (
    <m.div
      variants={variants}
      initial="hidden"
      animate="visible"
      className={className}
      {...rest}
    >
      {children}
    </m.div>
  );
}

export function MotionStaggerItem({
  yOffset = 10,
  className = '',
  children,
  ...rest
}) {
  const variants = createItemVariants(yOffset);
  return (
    <m.div variants={variants} className={className} {...rest}>
      {children}
    </m.div>
  );
}

/**
 * Accessible presence disclosure wrapper for accordions, menus, and tooltips.
 */
export function MotionDisclosure({
  open,
  preset = 'accordionExpansion',
  className = '',
  children,
}) {
  const reduced = Boolean(useReducedMotion());
  const variants = createMotionPreset(preset, { reducedMotion: reduced });

  return (
    <AnimatePresence initial={false}>
      {open && (
        <m.div
          initial={variants.initial}
          animate={variants.animate}
          exit={variants.exit}
          className={className}
        >
          {children}
        </m.div>
      )}
    </AnimatePresence>
  );
}
