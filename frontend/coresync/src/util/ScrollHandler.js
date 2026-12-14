import React, { useEffect, useState } from 'react';
import { useScroll } from '../context/ScrollContext';

const ScrollHandler = ({children}) => {
  const { setScrollRef, targetRef } = useScroll();
  const [current, setCurrent] = useState("main");

  useEffect(() => {
    const handleScroll = () => {
      if (targetRef) {
        return;
      }

      const navBarLinks = document.querySelectorAll('#navbar .cs-section-link');

      const position = window.scrollY + 200;
      navBarLinks.forEach((navBarLink) => {
        let section = document.querySelector(`#${navBarLink.dataset.hash}`);

        if (!section) return;

        if (current !== section.getAttribute("id") && position >= section.offsetTop && position <= (section.offsetTop + section.offsetHeight)) {
          setCurrent(section.getAttribute("id"));
          setScrollRef(section);
        }
      });
    };

    window.addEventListener('scroll', handleScroll, { passive: true });

    return () => {
      window.removeEventListener('scroll', handleScroll);
    };
  }, [setScrollRef, setCurrent, current, targetRef]);

  return (
    <>
      {children}
    </>
  );
};

export default ScrollHandler;
