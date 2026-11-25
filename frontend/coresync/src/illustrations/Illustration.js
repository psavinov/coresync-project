import React from 'react';
import styles from './Illustration.module.css';

const STAR = 'M0 -9l2.2 6.8L9 0l-6.8 2.2L0 9l-2.2-6.8L-9 0l6.8-2.2z';   // the logo's 4-point star
const star = (x, y, scale = 1, key = 's') => <path key={key} className={styles.star} transform={`translate(${x} ${y}) scale(${scale})`} d={STAR} />;

/** 160×120 line drawings for empty screens (plans/09 §9.5). Shapes only; a designer can replace them 1:1. */
const ART = {
  values: () => (
    <>
      <circle className={styles.backdrop} cx="80" cy="62" r="48" />
      <path className={styles.accent} d="M80 92s-26-15-26-34a14 14 0 0 1 26-7 14 14 0 0 1 26 7c0 19-26 34-26 34z" />
      <circle className={styles.dot} cx="80" cy="60" r="5" />
      {star(124, 26, 1, 'a')}{star(36, 30, 0.6, 'b')}
      <path className={styles.line} d="M28 104h104" />
    </>
  ),
  goals: () => (
    <>
      <circle className={styles.backdrop} cx="76" cy="64" r="48" />
      <circle className={styles.line} cx="76" cy="66" r="30" />
      <circle className={styles.line} cx="76" cy="66" r="16" />
      <circle className={styles.dot} cx="76" cy="66" r="4" />
      <path className={styles.accent} d="M76 66l38-38M104 28h10v10" />
      {star(128, 18, 0.8)}
    </>
  ),
  today: () => (
    <>
      <circle className={styles.backdrop} cx="80" cy="66" r="46" />
      <path className={styles.line} d="M22 92h116" />
      <path className={styles.accent} d="M54 92a26 26 0 0 1 52 0M80 50V38M52 62l-8-8M108 62l8-8" />
      <rect className={styles.line} x="62" y="100" width="36" height="14" rx="5" />
      <path className={styles.accent} d="M72 107l5 4 10-8" />
    </>
  ),
  report: () => (
    <>
      <circle className={styles.backdrop} cx="80" cy="62" r="48" />
      <rect className={styles.line} x="50" y="22" width="60" height="80" rx="6" />
      <path className={styles.line} d="M62 38h36M62 48h24" />
      <path className={styles.accent} d="M64 88V76M80 88V64M96 88V70" />
      {star(118, 24, 0.8)}
    </>
  ),
  community: () => (
    <>
      <circle className={styles.backdrop} cx="80" cy="64" r="48" />
      <circle className={styles.line} cx="56" cy="50" r="12" />
      <circle className={styles.line} cx="104" cy="50" r="12" />
      <path className={styles.line} d="M36 96a20 20 0 0 1 40 0M84 96a20 20 0 0 1 40 0" />
      <path className={styles.accent} d="M68 62q12 10 24 0" />
      {star(80, 76, 0.9)}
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
