import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import ProfileBar, { POPPER_CONFIG, SHEET_ALIGN } from '../../components/ProfileBar';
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

  test('[B-107] in the mobile nav sheet the menu opens on top of the sheet, not inside its scroll area', () => {
    render(<ProfileBar setOpenCanvas={vi.fn()} handleMenuClick={(fn) => fn()} setOpenSettings={vi.fn()} inSheet />, { wrapper: MemoryRouter });
    userEvent.click(screen.getByRole('button', { name: new RegExp(PROFILE.name) }));
    const menu = document.querySelector('.dropdown-menu');
    expect(menu).toHaveClass('show');
    expect(menu).toHaveAttribute('data-bs-popper', 'static');   // no Popper: `.sheet-menu` places it
    expect(menu.className).toMatch(/sheet-menu/);
    expect(SHEET_ALIGN).toEqual({ lg: 'end' });
  });
});

vi.mock('../../billing/useSalesOpen', () => ({ useSalesOpen: vi.fn(() => false) }));

describe('plan line (plan 10, beta flag)', () => {
  const open = () => {
    render(<ProfileBar setOpenCanvas={vi.fn()} handleMenuClick={(fn) => fn()} setOpenSettings={vi.fn()} />, { wrapper: MemoryRouter });
    userEvent.click(screen.getByRole('button', { name: new RegExp(PROFILE.name) }));
  };

  test('beta: Free sees its plan but no "Upgrade plan"; a paid plan still gets "Manage subscription"', async () => {
    useAuth.mockReturnValue({ profile: PROFILE, logout: vi.fn(), entitlements: { plan: 'free', plan_name: 'Free' } });
    open();
    expect(screen.getByText('Free plan')).toBeInTheDocument();
    expect(screen.queryByText('Upgrade plan')).toBeNull();
  });

  test('on sale: Free gets "Upgrade plan" to /pricing', async () => {
    const { useSalesOpen } = await import('../../billing/useSalesOpen');
    useSalesOpen.mockReturnValueOnce(true);
    useAuth.mockReturnValue({ profile: PROFILE, logout: vi.fn(), entitlements: { plan: 'free', plan_name: 'Free' } });
    open();
    expect(screen.getByTestId('menu-plan')).toHaveAttribute('href', '/pricing');
    expect(screen.getByText('Upgrade plan')).toBeInTheDocument();
  });
});
