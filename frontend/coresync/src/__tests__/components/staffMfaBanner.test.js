import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import StaffMfaBanner from '../../components/StaffMfaBanner';
import { useAuth } from '../../context/AuthContext';
import { PROFILE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const renderBanner = () => render(<MemoryRouter><StaffMfaBanner /></MemoryRouter>);

test('staff without two-step verification are asked to turn it on (I-13.05)', async () => {
  useAuth.mockReturnValue({ profile: { ...PROFILE, mfa_enabled: false }, entitlements: { staff_mfa_required: true } });
  const { container } = renderBanner();
  expect(screen.getByText('Your staff role needs two-step verification before you can use staff tools.')).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'Turn it on' })).toHaveAttribute('href', '/settings/account?setup=mfa')   // B-081: opens the setup;
  expect(await axeViolations(container)).toEqual([]);
  userEvent.click(screen.getByRole('button', { name: /close/i }));
  expect(screen.queryByRole('link', { name: 'Turn it on' })).toBeNull();
});

test('hidden for everyone else, and as soon as the profile shows MFA on', () => {
  useAuth.mockReturnValue({ profile: PROFILE, entitlements: { staff_mfa_required: false } });
  const { unmount } = renderBanner();
  expect(screen.queryByRole('alert')).toBeNull();
  unmount();
  useAuth.mockReturnValue({ profile: { ...PROFILE, mfa_enabled: true }, entitlements: { staff_mfa_required: true } });
  renderBanner();
  expect(screen.queryByRole('link', { name: 'Turn it on' })).toBeNull();
  useAuth.mockReturnValue({ profile: null, entitlements: null });
});
