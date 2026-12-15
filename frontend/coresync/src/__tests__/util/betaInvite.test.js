import { inviteFromLink, loadInviteRequired, openedFromInviteLink, resetInviteRequired } from '../../util/betaInvite';
import { jsonResponse } from '../../test-utils';

afterEach(() => { resetInviteRequired(); window.sessionStorage.clear(); window.history.replaceState(null, '', '/'); });

test('asks the API once whether an invite code is needed; an error counts as no', async () => {
  global.fetch = vi.fn(() => Promise.resolve(jsonResponse({ invite_required: true })));
  expect(await loadInviteRequired()).toBe(true);
  expect(await loadInviteRequired()).toBe(true);
  expect(global.fetch).toHaveBeenCalledTimes(1);
  expect(global.fetch.mock.calls[0][0]).toContain('/api/v1/signup/options');
  resetInviteRequired();
  global.fetch = vi.fn(() => Promise.reject(new TypeError('offline')));
  expect(await loadInviteRequired()).toBe(false);
});

test('an invite link\'s code is remembered for the visit', () => {
  expect(openedFromInviteLink()).toBe(false);
  window.history.replaceState(null, '', '/?invite=FAMILY');
  expect(openedFromInviteLink()).toBe(true);
  expect(inviteFromLink()).toBe('FAMILY');
  window.history.replaceState(null, '', '/pricing');
  expect(inviteFromLink()).toBe('FAMILY');
  expect(openedFromInviteLink()).toBe(false);
});
