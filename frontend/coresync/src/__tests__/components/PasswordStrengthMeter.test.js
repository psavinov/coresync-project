import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import PasswordStrengthMeter from '../../components/common/PasswordStrengthMeter';
import { estimatePasswordStrength } from '../../util/passwordStrength';

describe('passwordStrength (real zxcvbn-ts)', () => {
  test('scores a common password low and a passphrase high', async () => {
    expect((await estimatePasswordStrength('password')).score).toBe(0);
    expect((await estimatePasswordStrength('correct horse battery staple')).score).toBeGreaterThanOrEqual(3);
  });

  test('penalises user inputs', async () => {
    const plain = await estimatePasswordStrength('zebrastrudel');
    const withInputs = await estimatePasswordStrength('zebrastrudel', ['zebrastrudel@example.com', 'zebrastrudel']);
    expect(withInputs.score).toBeLessThan(plain.score);
  });
});

describe('PasswordStrengthMeter', () => {
  test('renders nothing for an empty password', () => {
    const { container } = render(<PasswordStrengthMeter password="" />);
    expect(container).toBeEmptyDOMElement();
  });

  test('shows a weak hint for a common password', async () => {
    render(<PasswordStrengthMeter password="password" />);
    await waitFor(() => expect(screen.getByText(/Password strength: Very weak/)).toBeInTheDocument());
    expect(screen.getByText(/Try a longer phrase/)).toHaveClass('text-danger');
  });

  test('shows a strong label without the hint', async () => {
    render(<PasswordStrengthMeter password="correct horse battery staple" />);
    await waitFor(() => expect(screen.getByText(/Password strength: (Strong|Very strong)/)).toBeInTheDocument());
    expect(screen.queryByText(/Try a longer phrase/)).toBeNull();
  });
});
