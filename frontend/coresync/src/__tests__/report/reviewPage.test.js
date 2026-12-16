import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import ReviewPage, { overdueGoals, reviewKey } from '../../report/ReviewPage';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as logApi from '../../util/api/actionLog.api';
import * as reportApi from '../../util/api/report.api';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/actionLog.api');
vi.mock('../../util/api/report.api');

const GOALS = [
  { ...GOAL, _id: 'g1', title: 'Weekly dinner', deadline: '2020-01-01T00:00:00' },
  { ...GOAL, _id: 'g2', title: 'Run 5k' },
  { ...GOAL, _id: 'g3', title: 'Read more' },
  { ...GOAL, _id: 'g4', title: 'Learn guitar' },
  { ...GOAL, _id: 'g5', title: 'Done already', achieved: true, deadline: '2020-01-01T00:00:00' },
];
const MISSED = [
  { action_id: 'a1', goal_id: 'g1', value_id: 'v1', summary: 'Walk', date: '2026-11-20' },
  { action_id: 'a2', goal_id: 'g2', value_id: 'v1', summary: 'Call', date: '2026-11-21' },
];

function renderReview(updateGoal = vi.fn()) {
  return render(
    <MemoryRouter><FeedbackProvider><ReviewPage goals={GOALS} values={[VALUE]} updateGoal={updateGoal} /></FeedbackProvider></MemoryRouter>,
  );
}

beforeEach(() => {
  localStorage.clear();
  useAuth.mockReturnValue({ profile: PROFILE });
  logApi.getMissedOccurrencesAPICall.mockImplementation((u, days, tk, ok) => ok(MISSED));
  logApi.checkInAPICall.mockImplementation((u, a, d, s, tk, ok) => ok({}));
  reportApi.createReportSnapshotAPICall.mockImplementation((u, body, tk, ok) => ok({ id: 'r9', trigger: 'review' }));
});

const next = () => userEvent.click(screen.getByRole('button', { name: 'Next' }));

describe('ReviewPage (I-02.22)', () => {
  test('a stepper with the current step marked; step 1 handles overdue goals', () => {
    const updateGoal = vi.fn();
    renderReview(updateGoal);
    const steps = within(screen.getByRole('navigation', { name: 'Review steps' })).getAllByRole('listitem');
    expect(steps).toHaveLength(3);
    expect(steps[0]).toHaveAttribute('aria-current', 'step');
    expect(screen.getByRole('heading', { level: 2, name: 'Overdue goals' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Update deadline: Weekly dinner' })).toHaveAttribute('href', '/app/goals/g1?edit=deadline');
    userEvent.click(screen.getByRole('button', { name: 'Mark achieved: Weekly dinner' }));
    expect(updateGoal).toHaveBeenCalledWith('u1', 'g1', { achieved: true }, PROFILE.token, expect.any(Function), expect.any(Function));
    userEvent.click(screen.getByRole('button', { name: 'Keep for now: Weekly dinner' }));
    expect(screen.getByText('No overdue goals. Great!')).toBeInTheDocument();
  });

  test('step 2 checks missed actions in one by one or skips them all; focus moves to the heading', async () => {
    renderReview();
    next();
    expect(logApi.getMissedOccurrencesAPICall).toHaveBeenCalledWith('u1', 7, PROFILE.token, expect.any(Function), expect.any(Function));
    const heading = screen.getByRole('heading', { level: 2, name: 'Not checked in yet' });
    await waitFor(() => expect(heading).toHaveFocus());
    userEvent.click(screen.getByRole('button', { name: /^Mark "Walk" on .* as done$/ }));
    expect(logApi.checkInAPICall).toHaveBeenCalledWith('u1', 'a1', '2026-11-20', 'done', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(screen.queryByText(/^Walk ·/)).toBeNull();
    userEvent.click(screen.getByRole('button', { name: 'Skip 1 action' }));
    expect(logApi.checkInAPICall).toHaveBeenLastCalledWith('u1', 'a2', '2026-11-21', 'skipped', PROFILE.token, expect.any(Function), expect.any(Function));
    expect(screen.getByText('Everything is checked in. Well done!')).toBeInTheDocument();
  });

  test('step 3 picks at most 3 focus goals; finishing saves a review snapshot', async () => {
    renderReview();
    next();
    next();
    expect(screen.queryByLabelText(/Done already/)).toBeNull();            // achieved goals can't be picked
    ['Weekly dinner', 'Run 5k', 'Read more'].forEach((title) => userEvent.click(screen.getByLabelText(new RegExp(`^${title}`))));
    expect(screen.getByLabelText(/^Learn guitar/)).toBeDisabled();
    expect(screen.getByText('Focus goals (3 of 3)')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Finish review' }));
    expect(reportApi.createReportSnapshotAPICall).toHaveBeenCalledWith('u1', { trigger: 'review', focus_goal_ids: ['g1', 'g2', 'g3'] },
      PROFILE.token, expect.any(Function), expect.any(Function));
    expect(await screen.findByRole('heading', { name: 'Review done' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Run 5k' })).toHaveAttribute('href', '/app/goals/g2');
    expect(screen.getByRole('link', { name: 'Open the report' })).toHaveAttribute('href', '/app/report/r9');   // RP-01: the one just saved
  });

  test('progress is kept per week, so leaving and coming back resumes the review', () => {
    const { unmount } = renderReview();
    next();
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    userEvent.click(screen.getByLabelText(/^Run 5k/));
    unmount();
    renderReview();
    expect(screen.getByRole('heading', { level: 2, name: "Next week's focus" })).toBeInTheDocument();
    expect(screen.getByLabelText(/^Run 5k/)).toBeChecked();
    userEvent.click(screen.getByRole('button', { name: /Step 1 of 3/ }));
    expect(screen.getByRole('heading', { level: 2, name: 'Overdue goals' })).toBeInTheDocument();
    expect(JSON.parse(localStorage.getItem(reviewKey('u1'))).step).toBe(0);
  });

  test('a failed save keeps the user on the last step', async () => {
    reportApi.createReportSnapshotAPICall.mockImplementation((u, body, tk, ok, err) => err({}));
    renderReview();
    next();
    next();
    userEvent.click(screen.getByRole('button', { name: 'Finish review' }));
    expect(await screen.findByText("We couldn't save your review. Please try again.")).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Finish review' })).toBeEnabled();
  });

  test('helpers', () => {
    expect(overdueGoals(GOALS).map((g) => g._id)).toEqual(['g1']);
    expect(reviewKey('u1', new Date(2026, 10, 27))).toBe('coresync.review.u1.2026-11-23');   // Monday of that week
  });

  test('no axe violations', async () => {
    const { container } = renderReview();
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe('ReviewPage: last week\'s focus (RP-05)', () => {
  test('the focus step starts from last week\'s open picks, with a hint; achieved ones are left out', async () => {
    reportApi.getFocusGoalsAPICall.mockImplementation((u, tk, ok) => ok({ since: '2026-11-22T08:00:00',
      goals: [{ _id: 'g2', title: 'Run 5k', achieved: false }, { _id: 'g5', title: 'Done already', achieved: true }] }));
    renderReview();
    await next();
    await next();
    expect(screen.getByLabelText(/^Run 5k/)).toBeChecked();
    expect(screen.getByLabelText(/^Read more/)).not.toBeChecked();
    expect(screen.getByText('Last week’s focus is ticked: keep, swap or drop.')).toBeInTheDocument();
  });

  test('a review already in progress keeps its own picks', async () => {
    localStorage.setItem(reviewKey(PROFILE._id), JSON.stringify({ step: 2, kept: [], focus: ['g3'], finished: false }));
    reportApi.getFocusGoalsAPICall.mockImplementation((u, tk, ok) => ok({ since: '2026-11-22T08:00:00',
      goals: [{ _id: 'g2', title: 'Run 5k', achieved: false }] }));
    renderReview();
    expect(screen.getByLabelText(/^Read more/)).toBeChecked();
    expect(screen.getByLabelText(/^Run 5k/)).not.toBeChecked();
    expect(screen.queryByText(/Last week’s focus is ticked/)).toBeNull();
  });
});
