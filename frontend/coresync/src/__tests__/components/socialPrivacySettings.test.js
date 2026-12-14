import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import SocialPrivacySettings, { completeness } from '../../components/profile/SocialPrivacySettings';
import { MATCH_LANGUAGES } from '../../components/profile/socialOptions';
import { LANGUAGE_FLAGS } from '../../i18n';
import { useAuth } from '../../context/AuthContext';
import { getProfileAPICall, previewCardAPICall, socialEligibilityAPICall, updateProfileFieldsAPICall } from '../../util/api/profile.api';
import { consentAPICall } from '../../util/api/user.api';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/profile.api', () => ({
  getProfileAPICall: vi.fn(), previewCardAPICall: vi.fn(), socialEligibilityAPICall: vi.fn(), updateProfileFieldsAPICall: vi.fn(),
}));
vi.mock('../../util/api/user.api', () => ({ consentAPICall: vi.fn() }));
vi.mock('../../components/profile/CitySetting', () => ({ default: () => <div>city setting</div> }));

const DOC = {
  intents: ['mentor'], languages: ['en'], life_stage: null, city_id: null, bio: null,
  social: { discoverable: false, invites_from: 'matches', consent_matching_values: { granted: true },
    show: { values: true, goals_categories: true, life_stage: true, city: false, age_bracket: false, bio: true } },
};
const CARD = { card: { card_id: 'preview', intents: ['mentor'], languages: ['en'], top_values: ['family'] },
  alias: 'Curious Otter', labels: { top_values: { family: 'Family' }, city: null }, city_generalised: false };

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
  useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' }, setProfile: vi.fn() });
  getProfileAPICall.mockResolvedValue(DOC);
  previewCardAPICall.mockResolvedValue(CARD);
  socialEligibilityAPICall.mockResolvedValue({ eligible: true, reasons: [] });
  updateProfileFieldsAPICall.mockImplementation((id, token, patch) => Promise.resolve({ ...DOC, ...patch }));
});
afterEach(() => vi.useRealTimers());

describe('Settings › Social & privacy (I-05.17)', () => {
  test('the preview shows the server card: alias, values, intents, no identity', async () => {
    render(<SocialPrivacySettings />);
    const card = await screen.findByTestId('card-preview');
    await waitFor(() => expect(card).toHaveTextContent('Curious Otter'));
    expect(card).toHaveTextContent('Family');
    expect(card).toHaveTextContent('To mentor someone');
    expect(previewCardAPICall).toHaveBeenCalledWith('u1', 't', {});
  });

  test('a change previews the draft at once and saves after a pause', async () => {
    render(<SocialPrivacySettings />);
    userEvent.click(await screen.findByLabelText('An accountability partner'));
    expect(previewCardAPICall).toHaveBeenLastCalledWith('u1', 't', { intents: ['mentor', 'accountability_partner'] });
    expect(updateProfileFieldsAPICall).not.toHaveBeenCalled();
    userEvent.click(screen.getByLabelText('Age bracket'));
    await act(async () => { vi.advanceTimersByTime(600); });
    expect(updateProfileFieldsAPICall).toHaveBeenCalledTimes(1);
    expect(updateProfileFieldsAPICall).toHaveBeenCalledWith('u1', 't', {
      intents: ['mentor', 'accountability_partner'], social: { show: { age_bracket: true } } });
    expect(await screen.findByText('Saved.')).toBeInTheDocument();
  });

  test('[B-082] a change not yet saved is sent at once when the settings close or the page goes away', async () => {
    const { unmount } = render(<SocialPrivacySettings />);
    userEvent.click(await screen.findByLabelText('An accountability partner'));
    expect(updateProfileFieldsAPICall).not.toHaveBeenCalled();
    unmount();                                                     // closed within the 0.5 s pause
    expect(updateProfileFieldsAPICall).toHaveBeenCalledTimes(1);
    expect(updateProfileFieldsAPICall).toHaveBeenCalledWith('u1', 't', { intents: ['mentor', 'accountability_partner'] }, { keepalive: true });
    await act(async () => { vi.advanceTimersByTime(600); });
    expect(updateProfileFieldsAPICall).toHaveBeenCalledTimes(1);    // the timer doesn't send it again

    updateProfileFieldsAPICall.mockClear();
    render(<SocialPrivacySettings />);
    userEvent.click(await screen.findByLabelText('Age bracket'));
    act(() => { window.dispatchEvent(new Event('pagehide')); });  // reload or closed tab
    expect(updateProfileFieldsAPICall).toHaveBeenCalledWith('u1', 't', { social: { show: { age_bracket: true } } }, { keepalive: true });
    act(() => { window.dispatchEvent(new Event('pagehide')); });  // nothing pending: no extra request
    expect(updateProfileFieldsAPICall).toHaveBeenCalledTimes(1);
  });

  test('[B-082] leaving with nothing pending sends nothing', async () => {
    const { unmount } = render(<SocialPrivacySettings />);
    await screen.findByLabelText('An accountability partner');
    unmount();
    expect(updateProfileFieldsAPICall).not.toHaveBeenCalled();
  });

  test('chat languages show decorative flags, include Hebrew, and save the code', async () => {
    render(<SocialPrivacySettings />);
    const hebrew = await screen.findByRole('checkbox', { name: 'Hebrew' });     // accessible name: no flag
    const label = document.querySelector('label[for="match-lang-he"]');
    expect(label.textContent).toBe('🇮🇱\u00a0Hebrew');
    expect(label.querySelector('[aria-hidden="true"]')).toHaveTextContent('🇮🇱');
    MATCH_LANGUAGES.forEach((code) => expect(LANGUAGE_FLAGS[code]).toMatch(/\p{Regional_Indicator}{2}/u));
    userEvent.click(hebrew);
    await act(async () => { vi.advanceTimersByTime(600); });
    expect(updateProfileFieldsAPICall).toHaveBeenCalledWith('u1', 't', { languages: ['en', 'he'] });
  });

  test('discoverable needs consent and lists what is missing', async () => {
    getProfileAPICall.mockResolvedValue({ ...DOC, social: { ...DOC.social, consent_matching_values: { granted: false } } });
    socialEligibilityAPICall.mockResolvedValue({ eligible: false, reasons: [
      { code: 'TOO_FEW_VALUES', params: { have: 1, need: 3 } }, { code: 'MATCHING_CONSENT_MISSING', params: {} }] });
    render(<SocialPrivacySettings />);
    expect(await screen.findByLabelText('Show me in “People like you”')).toBeDisabled();
    expect(screen.getByText('Add at least 3 values (you have 1).')).toBeInTheDocument();
    userEvent.click(screen.getByLabelText('Use my values and goals to find similar people'));
    expect(consentAPICall).toHaveBeenCalledWith('u1', 't', 'matching_values', true, 'settings', expect.any(Function), expect.any(Function));
  });

  test('switching discoverable on saves it', async () => {
    render(<SocialPrivacySettings />);
    userEvent.click(await screen.findByLabelText('Show me in “People like you”'));
    await act(async () => { vi.advanceTimersByTime(600); });
    expect(updateProfileFieldsAPICall).toHaveBeenCalledWith('u1', 't', { social: { discoverable: true } });
  });

  test('B-044: a bio field with a counter, saved on blur; "a short bio" in the hint jumps to it', async () => {
    render(<SocialPrivacySettings />);
    const hint = await screen.findByTestId('completeness');
    userEvent.click(within(hint).getByRole('button', { name: 'a short bio' }));
    const field = screen.getByLabelText('Short bio');
    expect(field).toHaveFocus();
    expect(field).toHaveAttribute('maxLength', '160');
    userEvent.type(field, 'Morning runner');
    expect(screen.getByText('14/160')).toBeInTheDocument();
    expect(updateProfileFieldsAPICall).not.toHaveBeenCalled();
    field.blur();
    await act(async () => { vi.advanceTimersByTime(600); });
    expect(updateProfileFieldsAPICall).toHaveBeenCalledWith('u1', 't', { bio: 'Morning runner' });
  });

  test('B-044: a bio the server rejects shows a field error, not a generic one', async () => {
    updateProfileFieldsAPICall.mockRejectedValueOnce(Object.assign(new Error('x'),
      { body: { fields: [{ field: 'bio', rule: 'content', params: { reasons: ['CONTACT_EMAIL'] } }] } }));
    render(<SocialPrivacySettings />);
    const field = await screen.findByLabelText('Short bio');
    userEvent.type(field, 'mail me a@b.co');
    field.blur();
    await act(async () => { vi.advanceTimersByTime(600); });
    expect(await screen.findByRole('alert')).toHaveTextContent(/contact details/);
  });

  test('completeness hint', async () => {
    expect(completeness(DOC)).toEqual({ percent: 40, missing: ['life_stage', 'city', 'bio'] });
    expect(completeness({ intents: ['x'], languages: ['en'], life_stage: 'student', city_id: '1', bio: 'hi' }).percent).toBe(100);
    render(<SocialPrivacySettings />);
    expect(await screen.findByTestId('completeness')).toHaveTextContent('Your card is 40% complete. Add: life stage, city, a short bio');
  });
});
