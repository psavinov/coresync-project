import { EVENTS, validateClientEvent } from '../../analytics/events';

describe('client analytics schema (I-14.01)', () => {
  test('accepts valid client events', () => {
    expect(validateClientEvent('suggestion_shown', { kind: 'goal', template_id: 'health.walk-8000-steps' }))
      .toEqual({ kind: 'goal', template_id: 'health.walk-8000-steps' });
    expect(validateClientEvent('onboarding_completed', { values: 3, goals: 2, actions: 5 })).toBeTruthy();
  });

  test.each([
    ['nope', {}, /unknown event/],
    ['user_signed_up', { method: 'password' }, /server event/],
    ['theme_changed', { theme: 'neon' }, /invalid value/],
    ['onboarding_step_viewed', { step: 'pick values', title: 'x' }, /unknown properties/],
    ['onboarding_completed', { values: 1.5 }, /invalid value/],
  ])('rejects %s', (name, props, error) => {
    expect(() => validateClientEvent(name, props)).toThrow(error);
  });

  test('schema has both sources', () => {
    const sources = new Set(Object.values(EVENTS).map((e) => e.source));
    expect(sources).toEqual(new Set(['server', 'client']));
  });
});
