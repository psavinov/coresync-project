import { renderHook } from '@testing-library/react';
import { useAuth } from '../../context/AuthContext';
import { FLAGS, useFlag } from '../../context/useFlag';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

test('reads flags from the entitlements; the fallback covers unknown and missing flags (I-14.09)', () => {
  useAuth.mockReturnValue({ entitlements: { flags: { sse: false, onboarding: 'b' } } });
  expect(renderHook(() => useFlag(FLAGS.SSE, true)).result.current).toBe(false);
  expect(renderHook(() => useFlag('onboarding', 'control')).result.current).toBe('b');
  expect(renderHook(() => useFlag(FLAGS.CANVAS_MAP, true)).result.current).toBe(true);    // flag doesn't exist
  expect(renderHook(() => useFlag(FLAGS.SOCIAL)).result.current).toBe(false);
  useAuth.mockReturnValue({ entitlements: null });                                       // not loaded yet
  expect(renderHook(() => useFlag(FLAGS.REPORT_V2, true)).result.current).toBe(true);
  useAuth.mockReturnValue(undefined);
  expect(renderHook(() => useFlag(FLAGS.SSE, true)).result.current).toBe(true);
});
