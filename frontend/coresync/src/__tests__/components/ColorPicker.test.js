import React, { useState } from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ColorPicker, { ColorDot } from '../../components/common/ColorPicker';
import { VALUE_PALETTE, nearestPaletteColor } from '../../styles/palette';

function Harness({ initial = '#E5533D', onChange = () => {} }) {
  const [color, setColor] = useState(initial);
  return <ColorPicker value={color} onChange={(c) => { setColor(c); onChange(c); }} />;
}

describe('ColorPicker (I-09.03)', () => {
  test('shows 12 swatches as a radio group with the current one checked', () => {
    render(<Harness />);
    expect(screen.getByRole('radiogroup', { name: 'Value colour' })).toBeInTheDocument();
    const radios = screen.getAllByRole('radio');
    expect(radios).toHaveLength(12);
    expect(screen.getByRole('radio', { name: 'Coral' })).toBeChecked();
    expect(screen.getByRole('radio', { name: 'Sky' })).not.toBeChecked();
  });

  test('is keyboard operable: arrows move and select, one tab stop', () => {
    const onChange = vi.fn();
    render(<Harness onChange={onChange} />);
    const coral = screen.getByRole('radio', { name: 'Coral' });
    expect(coral).toHaveAttribute('tabindex', '0');
    expect(screen.getByRole('radio', { name: 'Amber' })).toHaveAttribute('tabindex', '-1');
    coral.focus();
    fireEvent.keyDown(coral, { key: 'ArrowRight' });
    expect(onChange).toHaveBeenLastCalledWith('#F2A900');
    expect(screen.getByRole('radio', { name: 'Amber' })).toHaveFocus();
    fireEvent.keyDown(screen.getByRole('radio', { name: 'Amber' }), { key: 'ArrowLeft' });
    fireEvent.keyDown(screen.getByRole('radio', { name: 'Coral' }), { key: 'ArrowLeft' });   // wraps to Slate
    expect(onChange).toHaveBeenLastCalledWith('#64748B');
    expect(screen.getByRole('radio', { name: 'Slate' })).toHaveFocus();
  });

  test('preview shows the higher-contrast text colour', () => {
    render(<Harness initial="#1565C0" />);
    expect(screen.getByTestId('color-preview')).toHaveStyle({ color: '#ffffff' });
    userEvent.click(screen.getByRole('radio', { name: 'Sun' }));
    expect(screen.getByTestId('color-preview')).toHaveStyle({ color: '#111827' });
  });

  test('custom colour: hex input is validated', () => {
    const onChange = vi.fn();
    render(<Harness onChange={onChange} />);
    userEvent.click(screen.getByRole('button', { name: 'Custom colour' }));
    const input = screen.getByLabelText('Hex colour');
    userEvent.clear(input);
    userEvent.type(input, '12');
    expect(input).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByText(/Enter a 6-digit hex colour/)).toBeInTheDocument();
    userEvent.type(input, 'zz');                                       // non-hex characters are ignored
    expect(input).toHaveValue('#12');
    userEvent.type(input, '3456');
    expect(input).not.toHaveAttribute('aria-invalid', 'true');
    expect(onChange).toHaveBeenLastCalledWith('#123456');
  });

  test('warns about unreadable custom colours and suggests the nearest swatch', () => {
    render(<Harness />);
    userEvent.click(screen.getByRole('button', { name: 'Custom colour' }));
    const input = screen.getByLabelText('Hex colour');
    userEvent.clear(input);
    userEvent.type(input, '7a7a7a');
    expect(screen.getByRole('alert')).toHaveTextContent('hard to read');
    userEvent.click(screen.getByRole('button', { name: /Slate/ }));
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Slate' })).toBeChecked();
  });

  test('a readable custom colour has no warning', () => {
    render(<Harness />);
    userEvent.click(screen.getByRole('button', { name: 'Custom colour' }));
    const input = screen.getByLabelText('Hex colour');
    userEvent.clear(input);
    userEvent.type(input, '102030');
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  test('nearestPaletteColor and ColorDot', () => {
    expect(nearestPaletteColor('#e6543e').name).toBe('Coral');
    expect(nearestPaletteColor('#808080').hex).toBe(VALUE_PALETTE.find((c) => c.name === 'Slate').hex);
    const { container } = render(<ColorDot color="#1565C0" />);
    expect(container.firstChild).toHaveAttribute('aria-hidden', 'true');
  });
});
