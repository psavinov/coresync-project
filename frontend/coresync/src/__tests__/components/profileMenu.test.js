import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import ProfileBar, { POPPER_CONFIG } from '../../components/ProfileBar';
import { useAuth } from '../../context/AuthContext';
import { PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE, logout: vi.fn() }));

describe('profile menu position (B-007)', () => {
  test('default positioning (no fixed strategy, which misplaced the first open) and no upward flip', () => {
    expect(POPPER_CONFIG.strategy).toBeUndefined();
    expect(POPPER_CONFIG.modifiers).toEqual([{ name: 'flip', enabled: false }]);
  });

  test('the menu opens right-aligned under the name on the first click', () => {
    render(<ProfileBar setOpenCanvas={vi.fn()} handleMenuClick={(fn) => fn()} setOpenSettings={vi.fn()} />, { wrapper: MemoryRouter });
    userEvent.click(screen.getByRole('button', { name: new RegExp(PROFILE.name) }));
    const menu = document.querySelector('.dropdown-menu');
    expect(menu).toHaveClass('show');
    expect(menu).toHaveClass('dropdown-menu-end');
    expect(screen.getByText('Settings')).toBeInTheDocument();
  });
});
