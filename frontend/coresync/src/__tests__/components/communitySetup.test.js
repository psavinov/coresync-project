import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import CommunitySetup from '../../components/profile/CommunitySetup';
import { useAuth } from '../../context/AuthContext';
import { previewCardAPICall, socialEligibilityAPICall, updateProfileFieldsAPICall } from '../../util/api/profile.api';
import { consentAPICall } from '../../util/api/user.api';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/profile.api', () => ({
  getProfileAPICall: vi.fn(), previewCardAPICall: vi.fn(), socialEligibilityAPICall: vi.fn(), updateProfileFieldsAPICall: vi.fn(),
}));
vi.mock('../../util/api/user.api', () => ({ consentAPICall: vi.fn() }));

const OPEN = { eligible: false, reasons: [{ code: 'MATCHING_CONSENT_MISSING', params: {} }] };

beforeEach(() => {
  vi.clearAllMocks();
  useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' } });
  socialEligibilityAPICall.mockResolvedValue(OPEN);
  previewCardAPICall.mockResolvedValue({ card: { intents: ['mentee'], languages: ['en'] }, alias: 'Calm Heron', labels: {} });
  consentAPICall.mockImplementation((id, token, kind, granted, source, ok) => ok({}));
  updateProfileFieldsAPICall.mockImplementation((id, token, patch) => Promise.resolve({ ...patch }));
});

async function walkToPreview() {
  userEvent.click(await screen.findByLabelText('Use my values and goals to find similar people'));
  userEvent.click(screen.getByRole('button', { name: 'Next' }));
  expect(screen.getByRole('heading', { name: 'What are you looking for?' })).toHaveFocus();
  expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();       // pick at least one intent
  userEvent.click(screen.getByLabelText('A mentor'));
  userEvent.click(screen.getByRole('button', { name: 'Next' }));
  expect(await screen.findByText('Calm Heron')).toBeInTheDocument();
}

describe('Enable Community: 3-step setup (I-05.18)', () => {
  test('consent → intents and languages → preview → join saves everything at the end', async () => {
    const onDone = vi.fn();
    render(<CommunitySetup onDone={onDone} onCancel={vi.fn()} />);
    expect(screen.getByText('Step 1 of 3')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
    await walkToPreview();
    expect(previewCardAPICall).toHaveBeenLastCalledWith('u1', 't', { intents: ['mentee'], languages: ['en'] });
    expect(consentAPICall).not.toHaveBeenCalled();
    expect(updateProfileFieldsAPICall).not.toHaveBeenCalled();
    userEvent.click(screen.getByRole('button', { name: 'Join' }));
    await waitFor(() => expect(onDone).toHaveBeenCalled());
    expect(consentAPICall).toHaveBeenCalledWith('u1', 't', 'matching_values', true, 'community_setup', expect.any(Function), expect.any(Function));
    expect(updateProfileFieldsAPICall).toHaveBeenCalledWith('u1', 't',
      { intents: ['mentee'], languages: ['en'], social: { discoverable: true } });
  });

  test('cancelling at any step leaves the user private (nothing is written)', async () => {
    const onCancel = vi.fn();
    render(<CommunitySetup onDone={vi.fn()} onCancel={onCancel} />);
    await walkToPreview();
    userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(onCancel).toHaveBeenCalled();
    expect(consentAPICall).not.toHaveBeenCalled();
    expect(updateProfileFieldsAPICall).not.toHaveBeenCalled();
  });

  test.each([
    ['SOCIAL_AGE_RESTRICTED', { min_age: 18 }, 'Community features are for people aged 18 and over (add your date of birth in Profile).'],
    ['EMAIL_NOT_VERIFIED', {}, 'Confirm your email address.'],
  ])('%s blocks the setup with a clear message', async (code, params, message) => {
    socialEligibilityAPICall.mockResolvedValue({ eligible: false, reasons: [{ code, params }] });
    render(<CommunitySetup onDone={vi.fn()} onCancel={vi.fn()} />);
    expect(await screen.findByRole('alert')).toHaveTextContent(message);
    expect(screen.queryByLabelText('Use my values and goals to find similar people')).toBeNull();
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled();
  });

  test('a failed join says so and stays on the card', async () => {
    updateProfileFieldsAPICall.mockRejectedValue(new Error('Add at least three values first.'));
    const onDone = vi.fn();
    render(<CommunitySetup onDone={onDone} onCancel={vi.fn()} />);
    await walkToPreview();
    userEvent.click(screen.getByRole('button', { name: 'Join' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Add at least three values first.');
    expect(onDone).not.toHaveBeenCalled();
  });
});
