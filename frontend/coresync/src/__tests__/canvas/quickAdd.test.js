import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import QuickAdd from '../../canvas/QuickAdd';
import { draftState } from '../../canvas/ActionEditor';
import { useAuth } from '../../context/AuthContext';
import * as analytics from '../../analytics/client';
import { GOAL, jsonResponse, PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../analytics/client', async (importOriginal) => ({ ...(await importOriginal()), trackEvent: vi.fn() }));
vi.mock('../../util/api/suggestions.api', async (importOriginal) => ({
  ...(await importOriginal()),
  getActionSuggestionsAPICall: (u, g, o, t, ok) => ok([]),
}));

const RUN = { ...GOAL, _id: 'g2', title: 'Run a half marathon', value_id: 'v2' };
const HEALTH = { ...VALUE, _id: 'v2', title: 'Health' };
const ON = { features: {}, flags: { ai_coaching: true }, upgrades: {} };
const draft = (output) => ({ kind: 'draft', label: 'suggested', output: {
  summary: 'Run 8 km', repeat_rule: 'weekly', weekdays: [5], times_per_week: null, time: '09:00', start: null,
  goal_id: 'g2', goal_choices: [], type: 'min', confidence: {}, ...output } });

function renderQuickAdd(answer, props = {}) {
  fetch.mockImplementation(() => jsonResponse(answer));
  const addAction = vi.fn((u, data, t, ok) => ok({ _id: 'new', ...data }));
  const onAdded = vi.fn();
  render(<QuickAdd values={[VALUE, HEALTH]} goals={[GOAL, RUN]} addAction={addAction} onAdded={onAdded} {...props} />, FEEDBACK);
  return { addAction, onAdded };
}

const ask = (sentence) => {
  userEvent.type(screen.getByLabelText('Add an action in one sentence'), sentence);
  userEvent.click(screen.getByRole('button', { name: 'Draft it' }));
};

beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE, entitlements: ON });
  vi.useFakeTimers({ toFake: ['Date'] });
  vi.setSystemTime(new Date(2024, 4, 10, 8, 0, 0));               // a Friday
});
afterEach(() => vi.useRealTimers());

describe('Quick add (I-16.16)', () => {
  test('a sentence becomes a draft; Save in the editor creates it, nothing before', async () => {
    const { addAction, onAdded } = renderQuickAdd(draft());
    ask('Run 8 km every Saturday at 9am');
    const card = await screen.findByRole('group', { name: 'Action draft' });
    expect(card).toHaveTextContent('Run 8 km');
    expect(card).toHaveTextContent('Weekly · Sat · 09:00');
    const [, init] = fetch.mock.calls[0];
    expect(fetch.mock.calls[0][0]).toBe('http://api.test/api/v1/users/u1/ai/quick-add');
    expect(JSON.parse(init.body)).toEqual({ text: 'Run 8 km every Saturday at 9am' });
    expect(screen.getByLabelText(/What it's for/)).toHaveValue('g2');
    expect(addAction).not.toHaveBeenCalled();

    userEvent.click(screen.getByRole('button', { name: 'Review and save' }));
    expect(await screen.findByRole('button', { name: 'Save' })).toBeInTheDocument();
    expect(screen.getAllByText('Suggested').length).toBeGreaterThanOrEqual(3);       // summary, date/time, repeat
    expect(addAction).not.toHaveBeenCalled();
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(addAction).toHaveBeenCalledTimes(1));
    expect(addAction.mock.calls[0][1]).toMatchObject({
      goal_id: 'g2', value_id: 'v2', summary: 'Run 8 km', repeat: true, repeat_rule: 'weekly', type: 'min',
      start_date: '2024-05-11T09:00:00', end_date: null, duration_minutes: null,
    });
    expect(await screen.findByText('Action added.')).toBeInTheDocument();
    expect(analytics.trackEvent).toHaveBeenCalledWith('quick_add_saved', { actions: 1, edited: false });
    expect(onAdded).toHaveBeenCalled();
  });

  test('"N times a week" creates one weekly action on the spread weekdays (I-04.31)', async () => {
    const { addAction } = renderQuickAdd(draft({ summary: 'Jog', weekdays: [0, 2, 4], times_per_week: 3, time: '07:00' }));
    ask('Jog three times a week at 7');
    userEvent.click(await screen.findByRole('button', { name: 'Review and save' }));
    const days = await screen.findByRole('group', { name: 'On these days' });
    expect(within(days).getAllByRole('button', { pressed: true }).map((b) => b.textContent)).toEqual(['Mon', 'Wed', 'Fri']);
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(addAction).toHaveBeenCalledTimes(1));
    expect(addAction.mock.calls[0][1]).toMatchObject({ repeat_rule: 'weekly', weekdays: [0, 2, 4], start_date: '2024-05-10T07:00:00' });
    expect(await screen.findByText('Action added.')).toBeInTheDocument();
  });

  test('a tie or no goal: the user picks one before reviewing', async () => {
    renderQuickAdd(draft({ goal_id: null, goal_choices: ['g2', 'g1'] }));
    ask('Run with the family');
    const select = await screen.findByLabelText(/What it's for/);
    expect(select).toHaveValue('');
    expect(screen.getByRole('button', { name: 'Review and save' })).toBeDisabled();
    userEvent.selectOptions(select, 'g1');
    expect(screen.getByRole('button', { name: 'Review and save' })).toBeEnabled();
  });

  test('editing a suggested field clears its mark', async () => {
    renderQuickAdd(draft({ repeat_rule: null, weekdays: [], time: null }));
    ask('Run 8 km');
    userEvent.click(await screen.findByRole('button', { name: 'Review and save' }));
    const marks = screen.getAllByText('Suggested').length;
    userEvent.type(document.getElementById('summary'), ' fast');
    await waitFor(() => expect(screen.queryAllByText('Suggested').length).toBe(marks - 1));
  });

  test('crisis: the calm resources card, no draft', async () => {
    renderQuickAdd({ kind: 'resources', output: { category: 'self_harm', message: 'You are not alone.', resources: [] } });
    ask('I want to die');
    expect(await screen.findByText('You are not alone.')).toBeInTheDocument();
    expect(screen.queryByRole('group', { name: 'Action draft' })).not.toBeInTheDocument();
  });

  test('[I-04.32] no goal fits: the suggested value takes it as an everyday action', async () => {
    const { addAction } = renderQuickAdd(draft({ goal_id: null, value_id: 'v2', summary: 'Drink water' }), { goals: [] });
    ask('Drink water every Saturday at 9am');
    const select = await screen.findByLabelText(/What it's for/);
    expect(select).toHaveValue('value:v2');
    expect(within(select).getAllByRole('group').map((g) => g.label)).toEqual(['Everyday, no goal']);
    userEvent.click(screen.getByRole('button', { name: 'Review and save' }));
    userEvent.click(await screen.findByRole('button', { name: 'Save' }));
    await waitFor(() => expect(addAction).toHaveBeenCalledTimes(1));
    expect(addAction.mock.calls[0][1]).toMatchObject({ goal_id: null, value_id: 'v2', summary: 'Drink water', type: 'min' });
    expect(analytics.trackEvent).toHaveBeenCalledWith('quick_add_saved', { actions: 1, edited: false });
  });

  test('hidden without values or with the coaching flag off', () => {
    const { rerender } = render(<QuickAdd values={[]} goals={[]} addAction={vi.fn()} />, FEEDBACK);
    expect(screen.queryByText('Quick add')).not.toBeInTheDocument();
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: { ...ON, flags: { ai_coaching: false } } });
    rerender(<QuickAdd values={[VALUE]} goals={[GOAL]} addAction={vi.fn()} />);
    expect(screen.queryByText('Quick add')).not.toBeInTheDocument();
  });

  test('draftState: a named weekday or start day, else the next full hour', () => {
    const now = new Date(2024, 4, 10, 8, 20);
    expect(draftState({ summary: 'X', weekdays: [0], time: '07:00', repeat_rule: 'weekly' }, now).startDate)
      .toEqual(new Date(2024, 4, 13, 7, 0));
    expect(draftState({ summary: 'X', weekdays: [0, 5], time: '07:00', repeat_rule: 'weekly' }, now).startDate)
      .toEqual(new Date(2024, 4, 11, 7, 0));                                            // the nearest one, a Saturday
    expect(draftState({ summary: 'X', start: '2024-05-12', weekdays: [] }, now).startDate).toEqual(new Date(2024, 4, 12, 9, 0));
    expect(draftState({ summary: 'X', weekdays: [] }, now).startDate).toEqual(new Date(2024, 4, 10, 9, 0));
  });
});
