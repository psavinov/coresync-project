import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import RecapPage from '../../report/Recap';
import FocusStrip from '../../report/FocusStrip';
import { linkFor, notificationText } from '../../components/InboxPopover';
import { useAuth } from '../../context/AuthContext';
import { PROFILE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as reportApi from '../../util/api/report.api';
import { trackEvent } from '../../analytics/client';
import i18n from '../../i18n';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/report.api');
vi.mock('../../analytics/client', () => ({ trackEvent: vi.fn() }));

// jsdom has no PointerEvent: a MouseEvent with a pointerType is enough for the chart
if (!window.PointerEvent) {
  window.PointerEvent = class PointerEvent extends MouseEvent {
    constructor(type, init = {}) { super(type, init); this.pointerType = init.pointerType || 'mouse'; }
  };
}

const RECAP = {
  id: 'r2', created_at: '2026-11-22T08:00:00', trigger: 'weekly',
  cards: [
    { code: 'WEEK', params: { alignment: 72, delta: -4, done: 18, expected: 24 } },
    { code: 'MOVER', params: { value_id: 'v1', title: 'Health', delta: 6 } },
    { code: 'FOCUS', params: { moved: 1, total: 2, goals: [
      { goal_id: 'g1', title: 'Run 5k', achieved: false, done: 5, expected: 7, has_actions: true },
      { goal_id: 'g3', title: 'Sleep early', achieved: false, done: 0, expected: 0, has_actions: false }] } },
    { code: 'WINS', params: { achieved: ['Learn guitar'], streak: 5, best: 'follow_through' } },
    { code: 'NEXT', params: { insight: { code: 'GOALS_NO_ACTIONS', entity_ids: ['g3'], params: { count: 1 } } } },
  ],
};

function renderRecap(path = '/app/report/r2/recap?from=notification') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/app/report/:id/recap" element={<RecapPage reportId="r2" />} />
        <Route path="/app/report/:id" element={<p>Saved report page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE });
  reportApi.getReportRecapAPICall.mockImplementation((u, id, tk, ok) => ok(RECAP));
});

describe('Recap (RP-05)', () => {
  test('one card at a time, buttons and arrow keys move, focus goes to the heading; Esc returns to the report', async () => {
    renderRecap();
    expect(reportApi.getReportRecapAPICall).toHaveBeenCalledWith('u1', 'r2', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(trackEvent).toHaveBeenCalledWith('recap_opened', { source: 'notification' });
    const week = screen.getByRole('region', { name: 'Your week' });
    expect(week).toHaveTextContent('72 out of 100');
    expect(week).toHaveTextContent('Down 4 points since the report before. One small step below.');
    expect(week).toHaveTextContent('18 of 24 planned check-ins done in the last 7 days.');
    expect(screen.getByText('Card 1 of 5')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Previous' })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(screen.getByRole('heading', { name: 'Biggest mover' })).toHaveFocus();
    expect(screen.getByText('Health gained 6 points.')).toBeInTheDocument();
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    const focus = screen.getByRole('region', { name: 'Last week’s focus' });
    expect(focus).toHaveTextContent('1 of 2 focus goals moved.');
    expect(focus).toHaveTextContent('Run 5k: 5 of 7 done');
    expect(screen.getByRole('link', { name: 'Plan an action' })).toHaveAttribute('href', '/app/goals/g3?edit=action');
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    expect(screen.getByText('Your best follow-through so far')).toBeInTheDocument();
    expect(screen.getByText('Achieved: Learn guitar')).toBeInTheDocument();
    expect(screen.getByText('5-day check-in streak')).toBeInTheDocument();
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    expect(trackEvent).toHaveBeenCalledWith('recap_completed', {});
    expect(screen.getByRole('link', { name: 'Start the weekly review' })).toHaveAttribute('href', '/app/review');
    expect(screen.queryByRole('button', { name: 'Next' })).toBeNull();
    fireEvent.keyDown(window, { key: 'ArrowLeft' });
    expect(screen.getByRole('heading', { name: 'Wins' })).toBeInTheDocument();
    fireEvent.keyDown(window, { key: 'Escape' });
    expect(screen.getByText('Saved report page')).toBeInTheDocument();
  });

  test('a swipe moves like the buttons; a short drag does nothing', () => {
    renderRecap();
    const card = screen.getByRole('region', { name: 'Your week' });
    fireEvent.pointerDown(card, { clientX: 200 });
    fireEvent.pointerUp(card, { clientX: 180 });
    expect(screen.getByText('Card 1 of 5')).toBeInTheDocument();
    fireEvent.pointerDown(card, { clientX: 200 });
    fireEvent.pointerUp(card, { clientX: 100 });
    expect(screen.getByText('Card 2 of 5')).toBeInTheDocument();
  });

  test('a hidden or deleted report says it is no longer available', () => {
    reportApi.getReportRecapAPICall.mockImplementation((u, id, tk, ok, fail) => fail({ status: 404 }));
    renderRecap();
    expect(screen.getByText('This report is no longer available.')).toBeInTheDocument();
  });

  test('no axe violations', async () => {
    const { container } = renderRecap();
    await waitFor(() => screen.getByText('Card 1 of 5'));
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe('Focus strip and the weekly notification (RP-05)', () => {
  test('Today shows last review\'s focus goals as links; none → nothing', async () => {
    reportApi.getFocusGoalsAPICall.mockImplementation((u, tk, ok) => ok({ since: '2026-11-22', goals: [
      { _id: 'g1', title: 'Run 5k', achieved: false }, { _id: 'g2', title: 'Ship it', achieved: true }] }));
    const { unmount } = render(<MemoryRouter><FocusStrip /></MemoryRouter>);
    expect(screen.getByRole('region', { name: 'This week’s focus' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Run 5k' })).toHaveAttribute('href', '/app/goals/g1');
    expect(screen.getByRole('link', { name: 'Achieved: Ship it' })).toHaveAttribute('href', '/app/goals/g2');
    unmount();
    reportApi.getFocusGoalsAPICall.mockImplementation((u, tk, ok) => ok({ since: null, goals: [] }));
    const { container } = render(<MemoryRouter><FocusStrip /></MemoryRouter>);
    expect(container).toBeEmptyDOMElement();
  });

  test('the weekly notification says the numbers and opens the recap; others keep the report link', () => {
    const t = i18n.getFixedT('en', 'common');
    const weekly = { type: 'report.ready', i18n: { code: 'REPORT_READY', params: { alignment: 72, done: 18, expected: 24 } },
      data: { report_id: 'r2', trigger: 'weekly' } };
    expect(notificationText(t, weekly)).toBe('Your week: 72 out of 100, 18 of 24 done');
    expect(linkFor(weekly)).toBe('/app/report/r2/recap?from=notification');
    const old = { type: 'report.ready', i18n: { code: 'REPORT_READY', params: {} }, data: { report_id: 'r1' } };
    expect(notificationText(t, old)).toBe('Your weekly report is ready');
    expect(linkFor(old)).toBe('/app/report/r1');
  });
});

describe('RI-002: the report_recap rollout flag', () => {
  const flagsOff = { profile: PROFILE, entitlements: { flags: { report_recap: false } } };

  test('off: the recap route opens the saved report and nothing is fetched', () => {
    useAuth.mockReturnValue(flagsOff);
    renderRecap();
    expect(screen.getByText('Saved report page')).toBeInTheDocument();
    expect(reportApi.getReportRecapAPICall).not.toHaveBeenCalled();
  });

  test('off: no focus strip and no focus request', () => {
    useAuth.mockReturnValue(flagsOff);
    const { container } = render(<MemoryRouter><FocusStrip /></MemoryRouter>);
    expect(container).toBeEmptyDOMElement();
    expect(reportApi.getFocusGoalsAPICall).not.toHaveBeenCalled();
  });
});

