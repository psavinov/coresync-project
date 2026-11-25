/**
 * Value catalogue categories → icon names in the <Icon> registry (I-09.12, plans/09 §9.5, plans/03 categories).
 * Lucide covers all eight; unknown or missing categories get a neutral tag.
 */
export const VALUE_CATEGORIES = ['relationships', 'health', 'growth', 'career', 'finance', 'community', 'spirit', 'fun'];

export const CATEGORY_ICONS = {
  relationships: 'category-relationships',
  health: 'category-health',
  growth: 'category-growth',
  career: 'category-career',
  finance: 'category-finance',
  community: 'category-community',
  spirit: 'category-spirit',
  fun: 'category-fun',
};

export const categoryIcon = (category) => CATEGORY_ICONS[category] || 'category-other';
