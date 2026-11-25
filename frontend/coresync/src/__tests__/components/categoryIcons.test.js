import React from 'react';
import { render } from '@testing-library/react';
import Icon, { ICONS } from '../../components/common/Icon';
import { CATEGORY_ICONS, VALUE_CATEGORIES, categoryIcon } from '../../icons/categories';

describe('value category glyphs (I-09.12)', () => {
  test('each of the eight plan-03 categories maps to a registered icon', () => {
    expect(Object.keys(CATEGORY_ICONS)).toEqual(VALUE_CATEGORIES);
    VALUE_CATEGORIES.forEach((category) => {
      expect(ICONS[categoryIcon(category)]).toBeDefined();
      const { container, unmount } = render(<Icon name={categoryIcon(category)} />);
      expect(container.querySelector(`svg.cs-icon-category-${category}`)).not.toBeNull();
      unmount();
    });
  });

  test('unknown categories fall back to a neutral tag', () => {
    expect(categoryIcon('cooking')).toBe('category-other');
    expect(categoryIcon(undefined)).toBe('category-other');
    expect(ICONS['category-other']).toBeDefined();
  });
});
