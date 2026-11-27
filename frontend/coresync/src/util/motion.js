/** True when the user asked the OS for less motion (WCAG 2.3.3, I-04.20). */
export function prefersReducedMotion() {
  return typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/** `scrollIntoView` behaviour: smooth, or instant for reduced motion (JS scrolling ignores the CSS override). */
export function scrollBehavior() {
  return prefersReducedMotion() ? 'auto' : 'smooth';
}
