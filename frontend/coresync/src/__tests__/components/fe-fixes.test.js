/** Tests for the FE fixes that don't belong to a single existing component suite. */
import { act, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useState } from 'react';
import DialogShell from '../../components/common/DialogShell';
import Header from '../../components/Header';
import { ScrollProvider } from '../../context/ScrollContext';
import { useAuth } from '../../context/AuthContext';
import * as notificationApi from '../../util/api/notification.api';
import { clickable } from '../../util/a11y';
import { getContrastColor, normalizeHex, rgbToHex } from '../../util/colorUtil';
import { scoreClass } from '../../canvas/ReportDisplay';
import { normalizeRepeatRule, RECURRENCE_RULES } from '../../canvas/ActionEditor';
import { placeFromAddress, EDITABLE_FIELDS } from '../../components/Settings';
import { PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/notification.api');

describe('DialogShell', () => {
  function Harness({ onClose }) {
    const [open, setOpen] = useState(false);
    return (
      <>
        <button type="button" onClick={() => setOpen(true)}>open</button>
        {open && (
          <DialogShell onClose={() => { onClose(); setOpen(false); }} labelledBy="t">
            <h2 id="t">Title</h2>
            <button type="button">first</button>
            <button type="button">last</button>
          </DialogShell>
        )}
      </>
    );
  }

  test('moves focus in, traps Tab, closes on Escape and restores focus', () => {
    const onClose = vi.fn();
    render(<Harness onClose={onClose} />);
    const opener = screen.getByText('open');
    opener.focus();
    userEvent.click(opener);
    const dialog = screen.getByRole('dialog', { name: 'Title' });
    expect(dialog).toHaveFocus();

    screen.getByText('last').focus();
    fireEvent.keyDown(dialog, { key: 'Tab' });
    expect(screen.getByText('first')).toHaveFocus();
    fireEvent.keyDown(dialog, { key: 'Tab', shiftKey: true });
    expect(screen.getByText('last')).toHaveFocus();

    fireEvent.keyDown(dialog, { key: 'Escape' });
    expect(onClose).toHaveBeenCalled();
    expect(opener).toHaveFocus();
  });

  test('Escape is ignored while closing is disabled', () => {
    render(<DialogShell labelledBy="x"><span id="x">busy</span></DialogShell>);
    expect(() => fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })).not.toThrow();
  });

  test('keeps focus on an autofocused child', () => {
    render(<DialogShell><input aria-label="field" autoFocus /></DialogShell>);
    expect(screen.getByLabelText('field')).toHaveFocus();
  });
});

describe('clickable()', () => {
  test('activates with click, Enter and Space, not other keys', () => {
    const onActivate = vi.fn();
    render(<span {...clickable(onActivate, 'Do it')}>x</span>);
    const el = screen.getByRole('button', { name: 'Do it' });
    userEvent.click(el);
    fireEvent.keyDown(el, { key: 'Enter' });
    fireEvent.keyDown(el, { key: ' ' });
    fireEvent.keyDown(el, { key: 'a' });
    expect(onActivate).toHaveBeenCalledTimes(3);
  });
});

describe('Header notifications refresh (FE-09)', () => {
  beforeEach(() => {
    useAuth.mockReturnValue({ profile: PROFILE, login: vi.fn(), signup: vi.fn(), logout: vi.fn() });
    notificationApi.getNotificationsAPICall.mockImplementation((u, t, ok) => ok([]));
  });

  const renderHeader = () => render(<ScrollProvider><Header setOpenCanvas={vi.fn()} openCanvas={false} /></ScrollProvider>);

  test('reloads when the tab regains focus', () => {
    renderHeader();
    expect(notificationApi.getNotificationsAPICall).toHaveBeenCalledTimes(1);
    act(() => { window.dispatchEvent(new Event('focus')); });
    expect(notificationApi.getNotificationsAPICall).toHaveBeenCalledTimes(2);
  });

  test('reloads when the day changes', () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date(2024, 4, 10, 23, 59, 30));
    renderHeader();
    act(() => { vi.advanceTimersByTime(30 * 1000); });
    expect(notificationApi.getNotificationsAPICall).toHaveBeenCalledTimes(1);
    act(() => { vi.advanceTimersByTime(60 * 1000); });
    expect(notificationApi.getNotificationsAPICall).toHaveBeenCalledTimes(2);
  });

  test('uses the latest token after a refresh without re-subscribing', () => {
    const { rerender } = renderHeader();
    useAuth.mockReturnValue({ profile: { ...PROFILE, token: 'rotated' }, login: vi.fn(), signup: vi.fn(), logout: vi.fn() });
    rerender(<ScrollProvider><Header setOpenCanvas={vi.fn()} openCanvas={false} /></ScrollProvider>);
    expect(notificationApi.getNotificationsAPICall).toHaveBeenCalledTimes(1);
    act(() => { window.dispatchEvent(new Event('focus')); });
    expect(notificationApi.getNotificationsAPICall).toHaveBeenLastCalledWith('u1', 'rotated', expect.any(Function), expect.any(Function));
  });

  test('the bell is a labelled button', () => {
    notificationApi.getNotificationsAPICall.mockImplementation((u, t, ok) => ok([{ _id: 'a1', summary: 'x' }]));
    renderHeader();
    expect(screen.getByRole('button', { name: 'Notifications (1)' })).toBeInTheDocument();
  });

  test('nav items are keyboard accessible and the logo has an accessible name', () => {
    renderHeader();
    expect(screen.getByRole('button', { name: 'About' })).toHaveAttribute('tabindex', '0');
    expect(screen.getByRole('img', { name: 'CoreSync' })).toBeInTheDocument();
  });
});

describe('small helpers', () => {
  test('normalizeHex / contrast / rgbToHex', () => {
    expect(normalizeHex('#AbC')).toBe('#AAbbCC');
    expect(normalizeHex('nope')).toBeNull();
    expect(normalizeHex(undefined)).toBeNull();
    expect(getContrastColor('not a color')).toBe('#111827');
    expect(rgbToHex('#fff')).toBe('#ffffff');
    expect(rgbToHex(null)).toBe('#000000');
  });

  test.each([[undefined, 'bg-info'], [0, 'bg-success text-white'], [1.5, 'bg-warning text-black'], [3, 'bg-danger text-white']])(
    'scoreClass(%s)', (coefficient, expected) => {
      expect(scoreClass(coefficient)).toBe(expected);
    });

  test('recurrence rules use the backend names, legacy spellings are mapped', () => {
    expect(Object.keys(RECURRENCE_RULES)).toEqual(['daily', 'weekly', 'bi-weekly', 'monthly', 'yearly']);
    expect(normalizeRepeatRule('biWeekly')).toBe('bi-weekly');
    expect(normalizeRepeatRule('biweekly')).toBe('bi-weekly');
    expect(normalizeRepeatRule('nonsense')).toBe('daily');
  });

  test('placeFromAddress falls back through place types', () => {
    expect(placeFromAddress({ city: 'Madrid', country: 'Spain' })).toBe('Madrid, Spain');
    expect(placeFromAddress({ village: 'Cadaqués', country: 'Spain' })).toBe('Cadaqués, Spain');
    expect(placeFromAddress({ country: 'Spain' })).toBe('Spain');
    expect(placeFromAddress()).toBe('');
  });

  test('Settings only sends editable fields', () => {
    expect(EDITABLE_FIELDS).not.toContain('token');
    expect(EDITABLE_FIELDS).not.toContain('_id');
  });
});
