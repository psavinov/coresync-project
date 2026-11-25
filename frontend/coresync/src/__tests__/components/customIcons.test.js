import React from 'react';
import { render, screen } from '@testing-library/react';
import Icon, { ICONS } from '../../components/common/Icon';
import { CUSTOM_ICONS, CUSTOM_STROKE_WIDTH, TargetsLadderIcon } from '../../icons';
import IconPreview from '../../icons/IconPreview';

describe('CoreSync custom icons (I-09.11)', () => {
  test('all ten domain icons are registered in <Icon> and render on the 24 px grid with currentColor', () => {
    expect(Object.keys(CUSTOM_ICONS)).toEqual(['value', 'goal', 'sub-goal-branch', 'action', 'alignment', 'stretch',
      'streak', 'today', 'community', 'targets-ladder']);
    Object.keys(CUSTOM_ICONS).forEach((name) => {
      expect(ICONS[name]).toBe(CUSTOM_ICONS[name]);
      const { container, unmount } = render(<Icon name={name} />);
      const svg = container.querySelector('svg');
      expect(svg).toHaveAttribute('viewBox', '0 0 24 24');
      expect(svg).toHaveAttribute('stroke', 'currentColor');
      expect(svg).toHaveAttribute('stroke-width', String(CUSTOM_STROKE_WIDTH));
      expect(svg).toHaveAttribute('aria-hidden', 'true');
      unmount();
    });
  });

  test('a labelled custom icon is announced', () => {
    render(<Icon name="streak" label="7-day streak" />);
    expect(screen.getByRole('img', { name: '7-day streak' })).toBeInTheDocument();
  });

  test('targets ladder fills the steps up to the reached level', () => {
    const { container, rerender } = render(<TargetsLadderIcon level={2} />);
    const fills = () => [...container.querySelectorAll('path')].map((p) => p.getAttribute('fill'));
    expect(fills()).toEqual(['currentColor', 'currentColor', 'none']);
    rerender(<TargetsLadderIcon level={0} />);
    expect(fills()).toEqual(['none', 'none', 'none']);
  });

  test('the dev preview shows every custom icon at three sizes in light and dark', () => {
    const { container } = render(<IconPreview />);
    expect(container.querySelectorAll('[data-bs-theme="light"], [data-bs-theme="dark"]')).toHaveLength(2);
    expect(screen.getAllByText('targets-ladder')).toHaveLength(2);
    expect(container.querySelectorAll('svg[width="16"]').length).toBeGreaterThanOrEqual(20);
  });
});
