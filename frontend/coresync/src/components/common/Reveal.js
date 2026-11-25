import React, { useEffect, useRef, useState } from 'react';

/**
 * Entrance animation when the element scrolls into view (replaces AOS, I-09.06).
 * CSS lives in styles/base.css (`[data-reveal]`); reduced-motion users and browsers without
 * IntersectionObserver see the content immediately.
 */
export default function Reveal({ as: Tag = 'div', effect = 'fade-up', delay = 0, style, children, ...rest }) {
  const ref = useRef(null);
  const [shown, setShown] = useState(() => typeof window === 'undefined' || !('IntersectionObserver' in window));

  useEffect(() => {
    if (shown || !ref.current) return undefined;
    const observer = new window.IntersectionObserver((entries) => {
      if (entries.some((entry) => entry.isIntersecting)) {
        setShown(true);
        observer.disconnect();
      }
    }, { threshold: 0.1 });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, [shown]);

  return (
    <Tag
      ref={ref}
      data-reveal={effect}
      className={[rest.className, shown ? 'is-revealed' : ''].filter(Boolean).join(' ') || undefined}
      style={delay ? { ...style, '--cs-reveal-delay': `${delay}ms` } : style}
      {...Object.fromEntries(Object.entries(rest).filter(([key]) => key !== 'className'))}
    >
      {children}
    </Tag>
  );
}
