import { useState } from 'react';

/** Picks a value once per mount, so random quotes don't change on every render (FE-14). */
export default function useStableRandom(pick) {
  const [value] = useState(pick);
  return value;
}
