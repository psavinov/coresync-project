import { useEffect } from 'react';
import i18n from '../i18n';

const APP_NAME = 'CoreSync';

/**
 * Per-route page names (I-04.03, WCAG 2.4.2) as `common` catalogue keys (I-01.03). Pass the component's `t` so
 * titles follow a language change; without one the current i18n language is used.
 */
const ROUTE_TITLES = {
  landing: null, // the landing page is just the product name
  today: 'nav.today',
  values: 'nav.values',
  report: 'nav.report',
  review: 'nav.review',
  map: 'nav.map',
  community: 'nav.community',
  welcome: 'page_title.welcome',
  settings: 'nav.settings',
  accessibility: 'page_title.accessibility',
  pricing: 'page_title.pricing',
  checkoutSuccess: 'page_title.checkout_success',
  help: 'page_title.help',
  privacy: 'page_title.privacy',
  terms: 'page_title.terms',
  cookies: 'page_title.cookies',
  whatsNew: 'page_title.whats_new',
  adminKpis: 'page_title.admin_kpis',
  notFound: 'page_title.not_found',
};
const defaultT = (key, opts) => i18n.t(key, opts);

/** Route key for a pathname; detail routes (`/app/values/:id`, `/app/goals/:id`) are `value`/`goal`. */
export function routeKey(pathname) {
  if (/^\/app\/?$/.test(pathname)) return 'today';
  if (/^\/app\/values\/?$/.test(pathname)) return 'values';
  if (/^\/app\/values\/[^/]+\/?$/.test(pathname)) return 'value';
  if (/^\/app\/goals\/[^/]+\/?$/.test(pathname)) return 'goal';
  if (/^\/app\/report(\/|$)/.test(pathname)) return 'report';
  if (/^\/app\/review\/?$/.test(pathname)) return 'review';
  if (/^\/app\/map\/?$/.test(pathname)) return 'map';
  if (/^\/app\/community(\/(invites|contacts|chat\/[^/]+))?\/?$/.test(pathname)) return 'community';
  if (/^\/app\/welcome\/?$/.test(pathname)) return 'welcome';
  if (/^\/settings(\/|$)/.test(pathname)) return 'settings';
  if (/^\/accessibility\/?$/.test(pathname)) return 'accessibility';
  if (/^\/pricing\/?$/.test(pathname)) return 'pricing';
  if (/^\/billing\/success\/?$/.test(pathname)) return 'checkoutSuccess';
  if (/^\/help(\/[^/]+)?\/?$/.test(pathname)) return 'help';
  if (/^\/whats-new\/?$/.test(pathname)) return 'whatsNew';
  if (/^\/(privacy|terms|cookies)\/?$/.test(pathname)) return pathname.replace(/\//g, '');
  if (/^\/admin\/kpis\/?$/.test(pathname)) return 'adminKpis';
  if (/^\/(verify-email|confirm-email|cancel-email-change|reset-password|forgot-password)?\/?$/.test(pathname)) return 'landing';
  return 'notFound';
}

/**
 * The page's own name (also its h1): a value or goal detail uses that item's title, falling back to "Values"
 * while the data loads.
 */
export function pageHeading(pathname, { value, goal } = {}, t = defaultT) {
  const key = routeKey(pathname);
  if (key === 'value') return value?.title || t(ROUTE_TITLES.values);
  if (key === 'goal') return goal?.title || t(ROUTE_TITLES.values);
  return ROUTE_TITLES[key] ? t(ROUTE_TITLES[key]) : null;
}

/** `document.title`: "<page> – CoreSync", or just "CoreSync" on the landing page. */
export function documentTitle(pathname, items, t = defaultT) {
  const heading = pageHeading(pathname, items, t);
  return heading ? t('page_title.pattern', { page: heading }) : APP_NAME;
}

export function useDocumentTitle(title) {
  useEffect(() => {
    if (title) document.title = title;
  }, [title]);
}
