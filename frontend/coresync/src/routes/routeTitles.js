import { useEffect } from 'react';

export const APP_NAME = 'CoreSync';

/**
 * Per-route page names (I-04.03, WCAG 2.4.2). One table so I-01 can swap the strings for catalogue keys
 * (`title.today`, …) without touching the routes.
 */
export const ROUTE_TITLES = {
  landing: null, // the landing page is just the product name
  today: 'Today',
  values: 'Values',
  report: 'Report',
  settings: 'Settings',
  notFound: 'Page not found',
};

/** Route key for a pathname; detail routes (`/app/values/:id`, `/app/goals/:id`) are `value`/`goal`. */
export function routeKey(pathname) {
  if (/^\/app\/?$/.test(pathname)) return 'today';
  if (/^\/app\/values\/?$/.test(pathname)) return 'values';
  if (/^\/app\/values\/[^/]+\/?$/.test(pathname)) return 'value';
  if (/^\/app\/goals\/[^/]+\/?$/.test(pathname)) return 'goal';
  if (/^\/app\/report(\/|$)/.test(pathname)) return 'report';
  if (/^\/settings(\/|$)/.test(pathname)) return 'settings';
  if (/^\/(verify-email|reset-password|forgot-password)?\/?$/.test(pathname)) return 'landing';
  return 'notFound';
}

/**
 * The page's own name (also its h1): a value or goal detail uses that item's title, falling back to "Values"
 * while the data loads.
 */
export function pageHeading(pathname, { value, goal } = {}) {
  const key = routeKey(pathname);
  if (key === 'value') return value?.title || ROUTE_TITLES.values;
  if (key === 'goal') return goal?.title || ROUTE_TITLES.values;
  return ROUTE_TITLES[key];
}

/** `document.title`: "<page> – CoreSync", or just "CoreSync" on the landing page. */
export function documentTitle(pathname, items) {
  const heading = pageHeading(pathname, items);
  return heading ? `${heading} – ${APP_NAME}` : APP_NAME;
}

export function useDocumentTitle(title) {
  useEffect(() => {
    if (title) document.title = title;
  }, [title]);
}
