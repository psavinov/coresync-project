import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ReConsent from '../../components/ReConsent';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

describe('ReConsent (I-13.10)', () => {
  test('hidden when nothing is required or nobody is logged in', () => {
    for (const profile of [null, PROFILE, { ...PROFILE, consent_required: [] }, { ...PROFILE, consent_required: ['cookies'] }]) {
      useAuth.mockReturnValue({ profile, setProfile: vi.fn(), logout: vi.fn() });
      const { unmount } = render(<ReConsent />);
      expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
      unmount();
    }
  });

  test('accepting records every required document and clears the prompt', async () => {
    const setProfile = vi.fn();
    const profile = { ...PROFILE, consent_required: ['terms', 'privacy'] };
    useAuth.mockReturnValue({ profile, setProfile, logout: vi.fn() });
    fetch.mockImplementation(() => jsonResponse({ granted: true }, { status: 201 }));
    render(<ReConsent />);
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText('We updated our terms')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Privacy policy' })).toHaveAttribute('href', '/privacy');
    userEvent.click(screen.getByRole('button', { name: 'Accept and continue' }));
    await waitFor(() => expect(setProfile).toHaveBeenCalledWith({ ...profile, consent_required: [] }));
    const bodies = fetch.mock.calls.map(([url, init]) => [url, JSON.parse(init.body)]);
    expect(bodies).toEqual([
      ['http://api.test/api/v1/users/u1/consents', { kind: 'terms', granted: true, source: 'reconsent' }],
      ['http://api.test/api/v1/users/u1/consents', { kind: 'privacy', granted: true, source: 'reconsent' }],
    ]);
    expect(fetch.mock.calls[0][1].headers.Authorization).toBe('Bearer jwt-token');
  });

  test('shows the error and keeps the prompt when saving fails', async () => {
    const setProfile = vi.fn();
    useAuth.mockReturnValue({ profile: { ...PROFILE, consent_required: ['terms'] }, setProfile, logout: vi.fn() });
    fetch.mockReturnValue(jsonResponse({ error: 'Bad Request', message: 'Nope.' }, { ok: false, status: 400 }));
    render(<ReConsent />);
    expect(screen.getByText('We updated our terms of service')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Accept and continue' }));
    expect(await screen.findByText('Nope.')).toBeInTheDocument();
    expect(setProfile).not.toHaveBeenCalled();
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  test('the user can log out instead', () => {
    const logout = vi.fn();
    useAuth.mockReturnValue({ profile: { ...PROFILE, consent_required: ['privacy'] }, setProfile: vi.fn(), logout });
    render(<ReConsent />);
    userEvent.click(screen.getByRole('button', { name: 'Log out' }));
    expect(logout).toHaveBeenCalled();
  });
});
