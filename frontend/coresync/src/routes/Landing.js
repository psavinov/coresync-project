import React from 'react';
import Main from '../components/Main';
import About from '../components/About';
import Pricing from '../components/Pricing';
import Contact from '../components/Contact';

/** Marketing page at `/` (plans/04 §4.2). */
export default function Landing({ setOpenCanvas }) {
  return (
    <>
      <Main setOpenCanvas={setOpenCanvas} />
      <About />
      <Pricing />
      <Contact />
    </>
  );
}
