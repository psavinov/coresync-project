import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import GoalDetail from '../../canvas/GoalDetail';
import { actionFromSuggestion, groupByLevel, nextFullHour } from '../../canvas/ActionSuggestions';
import { CanvasProvider, useCanvas } from '../../context/CanvasContext';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import * as suggestionsApi from '../../util/api/suggestions.api';
import * as actionApi from '../../util/api/action.api';
import { GOAL, PROFILE, VALUE, jsonResponse } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/suggestions.api', async (importOriginal) => ({
  ...(await importOriginal()),
  getActionSuggestionsAPICall: vi.fn(),
  sendSuggestionEvents: vi.fn(),
}));
vi.mock('../../util/api/action.api', async (importOriginal) => ({
  ...(await importOriginal()),
  addActionsBatchAPICall: vi.fn(),
  deleteActionAPICall: vi.fn(() => Promise.resolve({})),
}));

const idea = (id, level, extra = {}) => ({ id: `family.dinner.${id}`, summary: `Idea ${id}`, target_level: level,
  repeat_rule: 'weekly', duration_minutes: 30, goal_template_ids: ['family.dinner'], ...extra });
const IDEAS = [idea('m1', 'min', { summary: 'Pick a date' }), idea('m2', 'min', { repeat_rule: null }), idea('m3', 'min'),
  idea('m4', 'min'), idea('d1', 'mid'), idea('x1', 'max', { repeat_rule: 'bi-weekly' })];

const sentEvents = () => suggestionsApi.sendSuggestionEvents.mock.calls.flatMap((call) => call[2]);

function Detail() {
  const canvas = useCanvas();
  return (
    <>
      <GoalDetail goal={GOAL} value={VALUE} goals={[GOAL]} actions={canvas.actions.filter((a) => a.goal_id === GOAL._id)}
        updateGoal={vi.fn()} addGoal={vi.fn()} deleteGoal={vi.fn()} addAction={vi.fn()} updateAction={vi.fn()}
        deleteAction={vi.fn()} addActions={canvas.addActions} />
      <output data-testid="count">{canvas.actions.length}</output>
    </>
  );
}

const renderDetail = () => render(
  <MemoryRouter initialEntries={[`/app/goals/${GOAL._id}`]}>
    <FeedbackProvider>
      <CanvasProvider>
        <Routes><Route path="/app/goals/:goalId" element={<Detail />} /></Routes>
      </CanvasProvider>
    </FeedbackProvider>
  </MemoryRouter>,
);

const rung = (level) => screen.getByText(level, { selector: 'p' }).closest('li');

beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE });
  fetch.mockReturnValue(jsonResponse([]));
  suggestionsApi.getActionSuggestionsAPICall.mockImplementation((u, goalId, opts, token, ok) => ok(IDEAS));
  actionApi.addActionsBatchAPICall.mockImplementation((u, list, token, ok) =>
    ok(list.map((body, i) => ({ ...body, _id: `new${i}`, user_id: 'u1' }))));
});

describe('action ideas: helpers (I-03.13)', () => {
  test('a suggestion becomes a create body: summary, level, repeat rule, next full hour, 12 weeks', () => {
    const now = new Date(2026, 4, 10, 9, 41);
    expect(nextFullHour(now)).toEqual(new Date(2026, 4, 10, 10, 0));
    expect(actionFromSuggestion(idea('a', 'mid', { repeat_rule: 'biweekly' }), GOAL, now)).toEqual({
      goal_id: GOAL._id, value_id: GOAL.value_id, summary: 'Idea a', type: 'mid', repeat: true, repeat_rule: 'bi-weekly',
      notify: false, start_date: '2026-05-10T10:00:00', end_date: null, duration_minutes: expect.anything(),
      template_id: 'family.dinner.a',
    });
    const once = actionFromSuggestion(idea('b', 'max', { repeat_rule: null, duration_minutes: 30 }), GOAL, now);
    expect(once).toMatchObject({ repeat: false, start_date: '2026-05-10T10:00:00', end_date: null, duration_minutes: 30 });
    expect(once).not.toHaveProperty('repeat_rule');
  });

  test('at most five per level, server order kept', () => {
    const many = Array.from({ length: 7 }, (_, i) => idea(i, 'min'));
    expect(groupByLevel([...many, idea('z', 'max')]).min.map((i) => i.id)).toHaveLength(5);
    expect(groupByLevel([idea('q', 'weird')]).min).toHaveLength(1);
  });
});

describe('suggested actions on the targets ladder (I-03.13)', () => {
  test('each rung shows its own ideas behind a disclosure; opening it reports them as shown', async () => {
    renderDetail();
    expect(suggestionsApi.getActionSuggestionsAPICall).toHaveBeenCalledWith('u1', GOAL._id, expect.objectContaining({ lang: 'en' }),
      'jwt-token', expect.any(Function), expect.any(Function));
    const minToggle = within(rung('Minimum')).getByRole('button', { name: 'Suggested actions (4)' });
    expect(within(rung('Target')).getByRole('button', { name: 'Suggested actions (1)' })).toBeInTheDocument();
    expect(sentEvents()).toEqual([]);
    userEvent.click(minToggle);
    expect(minToggle).toHaveAttribute('aria-expanded', 'true');
    expect(within(rung('Minimum')).getByText('Pick a date')).toBeInTheDocument();
    expect(within(rung('Minimum')).getByText('Once')).toBeInTheDocument();
    expect(sentEvents().map((e) => e.template_id)).toEqual(['family.dinner.m1', 'family.dinner.m2', 'family.dinner.m3', 'family.dinner.m4']);
    expect(await axeViolations(rung('Minimum'))).toEqual([]);
  });

  test('one-click Add creates the action with its repeat rule; Undo removes it again', async () => {
    renderDetail();
    userEvent.click(within(rung('Stretch')).getByRole('button', { name: 'Suggested actions (1)' }));
    userEvent.click(screen.getByRole('button', { name: 'Add: Idea x1' }));
    const [userId, list] = actionApi.addActionsBatchAPICall.mock.calls[0];
    expect(userId).toBe('u1');
    expect(list).toEqual([expect.objectContaining({ summary: 'Idea x1', type: 'max', repeat: true, repeat_rule: 'bi-weekly',
      template_id: 'family.dinner.x1' })]);
    expect(await screen.findByText("Added 'Idea x1'.")).toBeInTheDocument();
    expect(screen.getByTestId('count')).toHaveTextContent('1');
    expect(within(rung('Stretch')).getByText('Idea x1')).toBeInTheDocument();   // now a real action on the rung
    expect(within(rung('Stretch')).queryByRole('button', { name: /Suggested actions/ })).not.toBeInTheDocument();
    expect(sentEvents()).toContainEqual({ kind: 'action', event: 'accepted', template_id: 'family.dinner.x1', lang: 'en' });
    userEvent.click(screen.getByRole('button', { name: 'Undo' }));
    await waitFor(() => expect(screen.getByTestId('count')).toHaveTextContent('0'));
    expect(actionApi.deleteActionAPICall).toHaveBeenCalledWith('u1', 'new0', 'jwt-token');
    expect(await screen.findByText('Removed again.')).toBeInTheDocument();
  });

  test('"Add all 3 minimum actions" is one request and one Undo', async () => {
    renderDetail();
    userEvent.click(within(rung('Minimum')).getByRole('button', { name: 'Suggested actions (4)' }));
    userEvent.click(screen.getByRole('button', { name: 'Add all 3 minimum actions' }));
    expect(actionApi.addActionsBatchAPICall).toHaveBeenCalledTimes(1);
    expect(actionApi.addActionsBatchAPICall.mock.calls[0][1].map((a) => a.summary)).toEqual(['Pick a date', 'Idea m2', 'Idea m3']);
    expect(await screen.findByText('Added 3 actions.')).toBeInTheDocument();
    expect(screen.getByTestId('count')).toHaveTextContent('3');
    expect(within(rung('Minimum')).getByRole('button', { name: 'Suggested actions (1)' })).toBeInTheDocument();
    expect(within(rung('Target')).queryByRole('button', { name: /Add all/ })).not.toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Undo' }));
    await waitFor(() => expect(screen.getByTestId('count')).toHaveTextContent('0'));
    expect(actionApi.deleteActionAPICall).toHaveBeenCalledTimes(3);
  });

  test('Not relevant hides an idea and reports the dismissal; a failed add says so', async () => {
    renderDetail();
    userEvent.click(within(rung('Target')).getByRole('button', { name: 'Suggested actions (1)' }));
    userEvent.click(screen.getByRole('button', { name: 'Not relevant: Idea d1' }));
    expect(screen.queryByText('Idea d1')).not.toBeInTheDocument();
    expect(sentEvents()).toContainEqual({ kind: 'action', event: 'dismissed', template_id: 'family.dinner.d1', lang: 'en' });

    actionApi.addActionsBatchAPICall.mockImplementation((u, list, token, ok, fail) => fail(new Error('Nope')));
    userEvent.click(within(rung('Minimum')).getByRole('button', { name: 'Suggested actions (4)' }));
    userEvent.click(screen.getByRole('button', { name: 'Add: Pick a date' }));
    expect(await screen.findByText('Nope')).toBeInTheDocument();
    expect(screen.getByTestId('count')).toHaveTextContent('0');
  });

  test('[I-07.14, B-059] not on the plan: no request, no ideas, one upgrade note with the plans link', () => {
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: { features: { 'suggestions.actions': false } } });
    renderDetail();
    expect(suggestionsApi.getActionSuggestionsAPICall).not.toHaveBeenCalled();
    expect(screen.queryByRole('button', { name: /Suggested actions/ })).not.toBeInTheDocument();
    const note = screen.getByRole('note');
    expect(note).toHaveTextContent('Action ideas');
    expect(within(note).getByRole('link', { name: 'See what each plan includes' })).toHaveAttribute('target', '_blank');
  });

  test('no ideas: nothing extra on the ladder (and no upgrade note on a plan that has them)', () => {
    suggestionsApi.getActionSuggestionsAPICall.mockImplementation((u, g, o, t, ok) => ok([]));
    renderDetail();
    expect(screen.queryByRole('button', { name: /Suggested actions/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('note')).not.toBeInTheDocument();
  });
});
