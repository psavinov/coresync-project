import { prefersReducedMotion, scrollBehavior } from '../../util/motion';

const mockMatchMedia = (reduce) => {
  window.matchMedia = vi.fn((query) => ({ matches: reduce && query.includes('reduce'), media: query }));
};

describe('reduced motion (I-04.20)', () => {
  const original = window.matchMedia;
  afterEach(() => { window.matchMedia = original; });

  test('smooth scrolling unless the user asked for less motion', () => {
    mockMatchMedia(false);
    expect(prefersReducedMotion()).toBe(false);
    expect(scrollBehavior()).toBe('smooth');
    mockMatchMedia(true);
    expect(prefersReducedMotion()).toBe(true);
    expect(scrollBehavior()).toBe('auto');
  });

  test('no matchMedia means full motion', () => {
    window.matchMedia = undefined;
    expect(scrollBehavior()).toBe('smooth');
  });
});
