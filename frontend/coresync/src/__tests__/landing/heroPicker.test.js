import { HERO_IMAGES } from '../../landing/heroImages';
import { HERO_ORDER, LAST_KEY, SESSION_KEY, heroFor, pickHeroIndex, pinnedIndex, resolveHeroIndex } from '../../landing/heroPicker';

const store = (init = {}) => {
  const data = { ...init };
  return { getItem: (k) => (k in data ? data[k] : null), setItem: (k, v) => { data[k] = String(v); }, data };
};
// Deterministic "random" from a seed (mulberry32).
const seeded = (seed) => () => {
  seed = (seed + 0x6D2B79F5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
};

describe('hero picker (DS-25)', () => {
  test('the order lists every manifest image once, 5 per theme, pairs by index', () => {
    expect([...HERO_ORDER.light, ...HERO_ORDER.dark].sort()).toEqual(HERO_IMAGES.map((i) => i.id).sort());
    expect(HERO_ORDER.dark).toEqual(['D1', 'D5', 'D2', 'D3', 'D4']);   // L1↔D1, L2↔D5, L3↔D2, L4↔D3, L5↔D4
    expect(heroFor('light', 1).id).toBe('L2');
    expect(heroFor('dark', 1).id).toBe('D5');
  });

  test('every index is reachable and spread fairly over many sessions', () => {
    const counts = [0, 0, 0, 0, 0];
    for (let seed = 1; seed <= 2000; seed += 1) counts[pickHeroIndex({ session: store(), local: store(), random: seeded(seed) })] += 1;
    counts.forEach((n) => expect(n).toBeGreaterThan(300));
  });

  test('a new session never repeats the previous session index', () => {
    const local = store();
    let last = null;
    for (let seed = 1; seed <= 500; seed += 1) {
      const index = pickHeroIndex({ session: store(), local, random: seeded(seed) });
      expect(index).not.toBe(last);
      expect(local.data[LAST_KEY]).toBe(String(index));
      last = index;
    }
  });

  test('stable within a session, and fails soft when storage is blocked', () => {
    const session = store();
    const first = pickHeroIndex({ session, local: store(), random: seeded(7) });
    for (let seed = 1; seed < 50; seed += 1) expect(pickHeroIndex({ session, local: store(), random: seeded(seed) })).toBe(first);
    expect(session.data[SESSION_KEY]).toBe(String(first));
    const blocked = { getItem: () => { throw new Error('denied'); }, setItem: () => { throw new Error('denied'); } };
    expect(pickHeroIndex({ session: blocked, local: blocked, random: () => 0.99 })).toBe(4);
  });

  test('a switch of theme keeps the index and gives the paired image', () => {
    HERO_ORDER.light.forEach((id, i) => {
      expect(heroFor('light', i).id).toBe(id);
      expect(heroFor('dark', i).theme).toBe('dark');
    });
  });

  test('pinning: ?hero= where allowed, then the build-time pin, then Save-Data, then the session', () => {
    expect(pinnedIndex('L3')).toBe(2);
    expect(pinnedIndex('d5')).toBe(1);
    expect(pinnedIndex('3')).toBe(3);
    expect(pinnedIndex('X9')).toBeNull();
    const session = store({ [SESSION_KEY]: '4' });
    expect(resolveHeroIndex({ fixed: 'L1', query: 'L3', allowQuery: true, session })).toBe(2);
    expect(resolveHeroIndex({ fixed: 'L1', query: 'L3', allowQuery: false, session })).toBe(0);
    expect(resolveHeroIndex({ query: 'L3', allowQuery: true, session })).toBe(2);
    expect(resolveHeroIndex({ query: 'L3', allowQuery: false, session })).toBe(4);   // production ignores ?hero=
    expect(resolveHeroIndex({ saveData: true, session })).toBe(0);
    expect(resolveHeroIndex({ session, local: store() })).toBe(4);
  });
});
