import { render, screen } from '@testing-library/react';
import Avatar, { avatarCells, fallbackColor, hashSeed } from '../../components/common/Avatar';

describe('generated avatar (I-05.13)', () => {
  test('same seed, same pattern; different seeds differ', () => {
    expect(avatarCells('u-123')).toEqual(avatarCells('u-123'));
    expect(hashSeed('u-123')).toBe(hashSeed('u-123'));
    const patterns = new Set(['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'].map((s) => JSON.stringify(avatarCells(s))));
    expect(patterns.size).toBeGreaterThan(6);
  });

  test('mirrored left to right and never empty', () => {
    for (const seed of ['x', 'y', 'z', '', 'a-much-longer-user-id-0123456789']) {
      const cells = avatarCells(seed);
      expect(cells.length).toBeGreaterThan(0);
      const set = new Set(cells.map(([r, c]) => `${r},${c}`));
      cells.forEach(([r, c]) => expect(set.has(`${r},${4 - c}`)).toBe(true));
    }
  });

  test('renders the same SVG twice, in the value colour; an upload wins', () => {
    const { container, rerender } = render(<Avatar seed="u1" color="#1F9D6B" label="Ann" />);
    const first = container.innerHTML;
    expect(screen.getByRole('img', { name: 'Ann' })).toBeInTheDocument();
    expect(container.querySelector('rect').getAttribute('fill')).toBe('#1A8C5F');
    rerender(<Avatar seed="u1" color="#1F9D6B" label="Ann" />);
    expect(container.innerHTML).toBe(first);
    rerender(<Avatar seed="u1" color="#1F9D6B" label="Ann" imageUrl="https://img.test/a.webp" />);
    expect(screen.getByRole('img', { name: 'Ann' }).tagName).toBe('IMG');
  });

  test('without values a palette colour chosen by the seed', () => {
    expect(fallbackColor('u1')).toBe(fallbackColor('u1'));
    expect(fallbackColor('u1')).toMatch(/^#[0-9A-F]{6}$/);
    const { container } = render(<Avatar seed="u1" />);
    expect(container.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
  });
});
