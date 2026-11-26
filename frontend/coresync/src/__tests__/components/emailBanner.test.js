import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import EmailBanner from '../../components/shell/EmailBanner';
import { useAuth } from '../../context/AuthContext';
import { PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const show = (status) => {
  useAuth.mockReturnValue({ profile: { ...PROFILE, email_status: status } });
  return render(<MemoryRouter><EmailBanner /></MemoryRouter>);
};

describe('EmailBanner (I-11.12)', () => {
  test('bouncing address: asks to update it, linking to Settings', () => {
    show('undeliverable');
    expect(screen.getByRole('status')).toHaveTextContent(`Emails to ${PROFILE.email} are bouncing.`);
    expect(screen.getByRole('link', { name: 'Update email' })).toHaveAttribute('href', '/settings');
  });

  test('changed but not confirmed: asks to confirm', () => {
    show('unverified_fix');
    expect(screen.getByRole('status')).toHaveTextContent('confirm your new address');
  });

  test('hidden once the address is fine', () => {
    const { container } = show(null);
    expect(container).toBeEmptyDOMElement();
  });
});
