import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import AdminKpis, { bounds } from '../../routes/AdminKpis';
import StaffLinks from '../../components/StaffLinks';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const ROWS = [
  { date: '2026-11-20', complete: true, signups: 3, cohort_size: 2, dau: 4, wau: 9, mau: 20, follow_through_users_7d: 5,
    activation_rate: 0.5, retention_d1: 0.5, retention_d7: null, retention_d30: null, follow_through_rate_7d: 0.75, nps_score: 40,
    ai_acceptance_rate_7d: 0.25, ai_helpful_rate_7d: 0.5 },
  { date: '2026-11-21', complete: false, signups: 1, cohort_size: 1, dau: 6, wau: 10, mau: 21, follow_through_users_7d: 6,
    activation_rate: 1, retention_d1: null, retention_d7: null, retention_d30: null, follow_through_rate_7d: 0.8, nps_score: null,
    ai_acceptance_rate_7d: 0.4, ai_helpful_rate_7d: null },
];
const admin = (isAdmin) => useAuth.mockReturnValue({ profile: PROFILE, entitlements: { features: { 'admin.access': isAdmin } } });
const renderPage = () => render(<MemoryRouter><AdminKpis /></MemoryRouter>);

test('admins see the KPI charts with their numbers as tables (I-14.07)', async () => {
  admin(true);
  fetch.mockReturnValue(jsonResponse({ columns: [], items: ROWS, from: '2026-11-20', to: '2026-11-21' }));
  const { container } = renderPage();
  const northStar = (await screen.findByRole('heading', { name: 'North star: users following through (7 days)' })).closest('section');
  expect(within(northStar).getByText('Latest: Users: 6')).toBeInTheDocument();
  expect(within(northStar).getByRole('img')).toHaveAccessibleName(/line chart over 2 days/);
  const retention = screen.getByRole('heading', { name: 'Retention by sign-up day' }).closest('section');
  expect(within(retention).getByText('Latest: Day 1: 50 %, Day 7: –, Day 30: –')).toBeInTheDocument();
  expect(within(retention).getAllByRole('row')).toHaveLength(3);                   // header + 2 days
  expect(screen.getAllByText(/\(so far\)/).length).toBeGreaterThan(0);
  const ai = screen.getByRole('heading', { name: 'AI drafts (7 days)' }).closest('section');      // I-16.11
  expect(within(ai).getByText('Latest: Accepted: 40 %, Rated helpful: 50 %')).toBeInTheDocument();
  expect(fetch.mock.calls[0][0]).toBe('http://api.test/api/v1/admin/metrics?days=30');
  expect(await axeViolations(container)).toEqual([]);
  userEvent.selectOptions(screen.getByLabelText('Period'), '90');
  await waitFor(() => expect(fetch.mock.calls.at(-1)[0]).toBe('http://api.test/api/v1/admin/metrics?days=90'));
});

test('CSV export downloads the file the API names', async () => {
  admin(true);
  const blob = new Blob(['date\n']);
  fetch.mockImplementation((url) => (url.includes('metrics.csv')
    ? Promise.resolve({ ok: true, status: 200, blob: () => Promise.resolve(blob),
      headers: new Headers({ 'Content-Disposition': 'attachment; filename="coresync-kpis.csv"' }) })
    : jsonResponse({ columns: [], items: ROWS })));
  URL.createObjectURL = vi.fn(() => 'blob:x');
  URL.revokeObjectURL = vi.fn();
  const clicked = [];
  const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function record() { clicked.push(this.download); });
  renderPage();
  await screen.findByRole('heading', { name: 'Active users' });                       // rows loaded: button enabled
  userEvent.click(screen.getByRole('button', { name: 'Download CSV' }));
  await waitFor(() => expect(clicked).toEqual(['coresync-kpis.csv']));
  expect(fetch.mock.calls.some(([url]) => url === 'http://api.test/api/v1/admin/metrics.csv?days=30')).toBe(true);
  click.mockRestore();
});

test('non-admins are told it is admin-only and nothing is fetched; API refusals are shown', async () => {
  admin(false);
  const { unmount } = renderPage();
  expect(screen.getByRole('alert')).toHaveTextContent('This page is for admins only.');
  expect(fetch).not.toHaveBeenCalled();
  unmount();
  admin(true);
  fetch.mockReturnValue(jsonResponse({ code: 'MFA_REQUIRED', reason: 'login', message: 'Log in again with your authenticator code to use staff tools.', error: 'Unauthorized' }, { ok: false, status: 401 }));
  renderPage();
  expect(await screen.findByRole('alert')).toHaveTextContent(/authenticator code|two-step|Security settings/i);
});

test('the settings link appears for admins only; axis bounds', () => {
  admin(false);
  const { unmount } = render(<MemoryRouter><StaffLinks /></MemoryRouter>);
  expect(screen.queryByRole('link')).toBeNull();
  unmount();
  admin(true);
  render(<MemoryRouter><StaffLinks /></MemoryRouter>);
  expect(screen.getByRole('link', { name: 'KPI dashboard (staff)' })).toHaveAttribute('href', '/admin/kpis');
  expect(bounds(ROWS, ['dau'], false)).toEqual([0, 6]);
  expect(bounds(ROWS, ['activation_rate'], true)).toEqual([0, 100]);
  expect(bounds([{ nps_score: -35 }, { nps_score: 50 }], ['nps_score'], false)).toEqual([-40, 50]);
});
