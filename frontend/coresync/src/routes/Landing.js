import React from 'react';
import Main from '../components/Main';
import About from '../components/About';
import Pricing from '../components/Pricing';
import Contact from '../components/Contact';
import OrbitDivider from '../components/common/OrbitDivider';

/** Marketing page at `/` (plans/04 §4.2). */
export default function Landing({ setOpenCanvas }) {
  return (
    <>
      <Main setOpenCanvas={setOpenCanvas} />
      <About />
      <OrbitDivider />
      <Pricing />
      <OrbitDivider />
      <Contact />
    </>
  );
}
