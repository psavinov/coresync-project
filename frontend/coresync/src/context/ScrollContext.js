import React, { createContext, useCallback, useContext, useState, useMemo } from 'react';
import { scrollBehavior } from '../util/motion';

const ScrollContext = createContext();

export const ScrollProvider = ({ children }) => {
  const [scrollRef, setScrollRef] = useState(null);
  const [targetRef, setTargetRef] = useState(null);

  const scrollToElement = useCallback((id) => {
    const element = document.getElementById(id);
    if (element) {
      element.scrollIntoView({ behavior: scrollBehavior(), block: 'end' });
      setScrollRef(element);
    }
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
