import React from 'react';
import styles from './Illustration.module.css';

/*
 * Empty-state art (DS-18): the core-and-orbit motif. Each drawing has a Core-blue centre, thin orbits, the subject
 * in muted line, and exactly one Dawn element (the "highlight" of the screen). 160×120, tokens only, so it follows
 * the theme; forced-colours mode maps every part to system colours (Illustration.module.css).
 */
const core = (cx, cy, r = 7) => <circle className={styles.core} cx={cx} cy={cy} r={r} />;

const ART = {
  // Values: one core, the things that matter circling it; the Dawn dot is the value you're about to add.
  values: () => (
    <>
      <circle className={styles.backdrop} cx="80" cy="62" r="50" />
      <ellipse className={styles.orbit} cx="80" cy="62" rx="58" ry="22" transform="rotate(-16 80 62)" />
      <ellipse className={styles.orbit} cx="80" cy="62" rx="34" ry="12" transform="rotate(-16 80 62)" />
      {core(80, 62, 9)}
      <circle className={styles.planet} cx="47" cy="74" r="6" />
      <circle className={styles.planet} cx="111" cy="52" r="4.5" />
      <circle className={styles.dawn} cx="132" cy="38" r="6" />
    </>
  ),
  // Goals: rings of a target (minimum · target · stretch), a path from outside to the core; Dawn marks the stretch ring.
  goals: () => (
    <>
      <circle className={styles.backdrop} cx="80" cy="62" r="50" />
      <circle className={styles.orbit} cx="80" cy="62" r="40" />
      <circle className={styles.orbit} cx="80" cy="62" r="25" />
      {core(80, 62)}
      <path className={styles.accent} d="M22 108Q40 70 72 66" />
      <path className={styles.accent} d="M64 60l9 6-8 7" />
      <circle className={styles.dawn} cx="108" cy="33" r="5.5" />
    </>
  ),
  // Today: the Dawn sun rising over the horizon, its orbit above; the core is today's check-in.
  today: () => (
    <>
      <circle className={styles.backdrop} cx="80" cy="60" r="50" />
      <path className={styles.dawn} d="M56 84a24 24 0 0 1 48 0z" />
      <path className={styles.orbit} d="M30 84a50 50 0 0 1 100 0" />
      <path className={styles.line} d="M18 84h124" />
      <path className={styles.line} d="M48 98h64" />
      {core(46, 41, 6)}
      <path className={styles.onCore} d="M43.4 41l1.9 1.8 3.4-3.6" />
    </>
  ),
  // Report: a page with a score dial (orbit arc around the core); Dawn is the highlight dot on the arc.
  report: () => (
    <>
      <circle className={styles.backdrop} cx="80" cy="62" r="50" />
      <rect className={styles.line} x="48" y="18" width="64" height="88" rx="8" />
      <path className={styles.line} d="M60 34h40M60 44h24" />
      <path className={styles.orbit} d="M65.9 89.1a20 20 0 1 1 28.2 0" />
      <path className={styles.accent} d="M65.9 89.1a20 20 0 0 1 18.6-33.6" />
      {core(80, 75, 5)}
      <circle className={styles.dawn} cx="84.5" cy="55.5" r="4.5" />
    </>
  ),
  // Community: two cores, their orbits overlapping; the shared Dawn point is where you meet.
  community: () => (
    <>
      <circle className={styles.backdrop} cx="80" cy="62" r="50" />
      <circle className={styles.orbit} cx="60" cy="62" r="28" />
      <circle className={styles.orbit} cx="100" cy="62" r="28" />
      {core(60, 62)}
      {core(100, 62)}
      <circle className={styles.dawn} cx="80" cy="42.4" r="5.5" />
      <path className={styles.line} d="M44 104h72" />
    </>
  ),
};

export const ILLUSTRATIONS = Object.keys(ART);

/** Decorative by default (the surrounding text says what's empty); pass `label` if it carries meaning. */
export default function Illustration({ name, label, className = '' }) {
  const Art = ART[name];
  if (!Art) throw new Error(`Unknown illustration "${name}"`);
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 160 120"
      className={`${styles.art} ${className}`.trim()}
      data-illustration={name}
      {...(label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': 'true', focusable: 'false' })}
    >
      <Art />
    </svg>
  );
}
