import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import PrivacySettings from '../../components/PrivacySettings';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

describe('PrivacySettings (I-14.05)', () => {
  test('analytics consent is off by default and saved as a consent record', async () => {
    const setProfile = vi.fn();
    useAuth.mockReturnValue({ profile: PROFILE, setProfile });
    fetch.mockReturnValue(jsonResponse({ kind: 'analytics', granted: true }, { status: 201 }));
    render(<PrivacySettings />);
    const toggle = screen.getByLabelText('Use my activity to improve CoreSync');
    expect(toggle).not.toBeChecked();
    userEvent.click(toggle);
    await waitFor(() => expect(setProfile).toHaveBeenCalledWith({ ...PROFILE, analytics_consent: true }));
    const [url, init] = fetch.mock.calls[0];
    expect(url).toBe('http://api.test/api/v1/users/u1/consents');
    expect(JSON.parse(init.body)).toEqual({ kind: 'analytics', granted: true, source: 'settings' });
    expect(await screen.findByText('Saved.')).toBeInTheDocument();
  });

  test('withdrawing and errors', async () => {
    const setProfile = vi.fn();
    useAuth.mockReturnValue({ profile: { ...PROFILE, analytics_consent: true }, setProfile });
    fetch.mockReturnValue(jsonResponse({ message: 'Nope.' }, { ok: false, status: 500 }));
    render(<PrivacySettings />);
    userEvent.click(screen.getByLabelText('Use my activity to improve CoreSync'));
    expect(await screen.findByText(/Nope\./)).toBeInTheDocument();
    expect(setProfile).not.toHaveBeenCalled();
    expect(JSON.parse(fetch.mock.calls[0][1].body).granted).toBe(false);
  });

  test('renders nothing when logged out', () => {
    useAuth.mockReturnValue({ profile: null, setProfile: vi.fn() });
    const { container } = render(<PrivacySettings />);
    expect(container).toBeEmptyDOMElement();
  });
});
