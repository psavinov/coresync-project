import React, { createContext, useCallback, useContext, useState, useMemo } from 'react';
import { scrollBehavior } from '../util/motion';

const ScrollContext = createContext();

export const ScrollProvider = ({ children }) => {
  const [scrollRef, setScrollRef] = useState(null);
  const [targetRef, setTargetRef] = useState(null);

  /**
   * Scroll a section's top into view (below the fixed header: sections set `scroll-margin-top`). Called only for
   * an explicit navigation (header link, initial #hash); the scroll position itself only moves the highlight (B-002).
   * If the section isn't rendered yet (coming from /app, /help… to the landing page), retry for up to ~2 s of frames:
   * the landing chunk may still be downloading on a first visit (B-035).
   */
  const scrollToElement = useCallback((id, attempts = 120) => {
    const element = id ? document.getElementById(String(id).replace(/^#/, '')) : null;
    if (!element) {
      if (attempts > 0 && typeof window.requestAnimationFrame === 'function') {
        window.requestAnimationFrame(() => scrollToElement(id, attempts - 1));
      }
      return;
    }
    element.scrollIntoView({ behavior: scrollBehavior(), block: 'start' });
    setScrollRef(element);
  }, []);

  // Memoize the context value to prevent unnecessary re-renders
  const contextValue = useMemo(() => ({
    scrollRef,
    scrollToElement,
    setScrollRef,
    targetRef,
    setTargetRef
  }), [scrollRef, scrollToElement, targetRef]);

  return (
    <ScrollContext.Provider value={contextValue}>
      {children}
    </ScrollContext.Provider>
  );
};

export const useScroll = () => useContext(ScrollContext);
