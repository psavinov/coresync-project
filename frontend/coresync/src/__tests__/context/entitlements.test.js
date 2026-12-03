import { act, renderHook, waitFor } from '@testing-library/react';
import { AuthProvider, useAuth } from '../../context/AuthContext';
import { useEntitlement, usePlan } from '../../context/useEntitlement';
import * as userApi from '../../util/api/user.api';
import { ApiError, request } from '../../util/api/client';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../util/api/user.api');

const FREE = { features: { 'actions.google_calendar': true, 'values.max': 10, 'social.chat': false }, roles: ['free'], plan: 'free', plan_name: 'Free' };
const PREMIUM = { features: { 'actions.google_calendar': true, 'values.max': null, 'social.chat': true }, roles: ['premium', 'free'], plan: 'premium', plan_name: 'Premium' };

const wrapper = ({ children }) => <AuthProvider>{children}</AuthProvider>;
const setup = () => renderHook(() => ({
  auth: useAuth(), chat: useEntitlement('social.chat'), values: useEntitlement('values.max'), plan: usePlan(),
}), { wrapper });

const signIn = (result, token = 'jwt-1') => {
  userApi.loginAPICall.mockImplementation((e, p, ok) => ok({ ...PROFILE, token }));
  act(() => result.current.auth.login('ada@example.com', 'pw'));
};

beforeEach(() => {
  vi.resetAllMocks();
  localStorage.clear();
});

test('unknown while signed out', () => {
  const { result } = setup();
  expect(result.current.chat).toBeUndefined();
  expect(result.current.plan).toBeNull();
  expect(userApi.getEntitlementsAPICall).not.toHaveBeenCalled();
});

test('loaded after login with the access token', async () => {
  userApi.getEntitlementsAPICall.mockResolvedValue(FREE);
  const { result } = setup();
  signIn(result);
  await waitFor(() => expect(result.current.chat).toBe(false));
  expect(userApi.getEntitlementsAPICall).toHaveBeenCalledWith('jwt-1');
  expect(result.current.values).toBe(10);
  expect(result.current.plan).toEqual({ plan: 'free', plan_name: 'Free', roles: ['free'] });
});

test('the hook re-renders after an entitlement refresh', async () => {
  userApi.getEntitlementsAPICall.mockResolvedValueOnce(FREE).mockResolvedValueOnce(PREMIUM);
  const { result } = setup();
  signIn(result);
  await waitFor(() => expect(result.current.chat).toBe(false));
  await act(() => result.current.auth.refreshEntitlements());
  expect(result.current.chat).toBe(true);
  expect(result.current.values).toBeNull();                       // null = unlimited, not unknown
  expect(result.current.plan.plan_name).toBe('Premium');
});

test('reloaded when the token is refreshed, cleared on logout', async () => {
  userApi.getEntitlementsAPICall.mockResolvedValueOnce(FREE).mockResolvedValueOnce(PREMIUM);
  userApi.refreshTokenAPICall.mockImplementation((ok) => ok({ ...PROFILE, token: 'jwt-2' }));
  const { result } = setup();
  signIn(result);
  await waitFor(() => expect(result.current.chat).toBe(false));
  await act(() => result.current.auth.refresh());
  await waitFor(() => expect(result.current.chat).toBe(true));
  expect(userApi.getEntitlementsAPICall).toHaveBeenLastCalledWith('jwt-2');
  act(() => result.current.auth.logout());
  expect(result.current.chat).toBeUndefined();
});

test('a failed load keeps the last known entitlements', async () => {
  userApi.getEntitlementsAPICall.mockResolvedValueOnce(FREE).mockRejectedValueOnce(new ApiError('offline'));
  const { result } = setup();
  signIn(result);
  await waitFor(() => expect(result.current.chat).toBe(false));
  await act(() => result.current.auth.refreshEntitlements());
  expect(result.current.chat).toBe(false);
});

test('a 403 "not on your plan" from any API call reloads them', async () => {
  userApi.getEntitlementsAPICall.mockResolvedValueOnce(PREMIUM).mockResolvedValueOnce(FREE);
  const { result } = setup();
  signIn(result);
  await waitFor(() => expect(result.current.chat).toBe(true));
  global.fetch = vi.fn(() => jsonResponse({ error: 'Forbidden', code: 'FEATURE_NOT_AVAILABLE', feature: 'social.chat' },
    { ok: false, status: 403 }));
  await act(async () => {
    await expect(request('POST', '/x', { token: 'jwt-1' })).rejects.toBeInstanceOf(ApiError);
  });
  await waitFor(() => expect(result.current.chat).toBe(false));
});
