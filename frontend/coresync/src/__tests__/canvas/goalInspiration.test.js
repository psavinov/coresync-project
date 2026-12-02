import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import GoalEditor from '../../canvas/GoalEditor';
import { deadlineForHorizon, goalDraftFrom } from '../../canvas/GoalInspiration';
import { useAuth } from '../../context/AuthContext';
import * as suggestionsApi from '../../util/api/suggestions.api';
import { formatIsoDay } from '../../util/dates';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/suggestions.api', async (importOriginal) => ({
  ...(await importOriginal()),
  getGoalSuggestionsAPICall: vi.fn(),
  sendSuggestionEvents: vi.fn(),
}));

const idea = (n, extra = {}) => ({
  id: `family.idea-${n}`, title: `Idea ${n}`, min: `min ${n}`, mid: `mid ${n}`, max: `max ${n}`,
  horizon: 'ongoing', default_weight: 3, value_keys: ['family'], ...extra,
});
const IDEAS = [idea(1, { title: 'Have a weekly family dinner', min: 'Once a month', mid: 'Every other week',
  max: 'Every week, phones away', horizon: '3m', default_weight: 4 }),
...Array.from({ length: 13 }, (_, i) => idea(i + 2))];

const renderEditor = (overrides = {}) => {
  const props = {
    value: VALUE, selectedGoal: null, setOpen: vi.fn(), currentGoals: [], addGoal: vi.fn(),
    setSelectedGoal: vi.fn(), updateGoal: vi.fn(), parentGoalId: undefined, ...overrides,
  };
  render(<GoalEditor {...props} />);
  return props;
};

const sentEvents = () => suggestionsApi.sendSuggestionEvents.mock.calls.flatMap((call) => call[2]);

beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE });
  suggestionsApi.getGoalSuggestionsAPICall.mockImplementation((u, valueId, opts, token, ok) => ok(IDEAS));
});

describe('goal ideas from the template (I-03.12)', () => {
  test('a horizon suggests a deadline: none for ongoing, 3 months, 1 year', () => {
    const today = new Date(2026, 0, 31);
    expect(deadlineForHorizon('ongoing', today)).toBeNull();
    expect(formatIsoDay(deadlineForHorizon('3m', today))).toBe('2026-04-30');
    expect(formatIsoDay(deadlineForHorizon('1y', today))).toBe('2027-01-31');
    expect(goalDraftFrom({ id: 'x', title: 'T', default_weight: 9 }).weight).toBe(5);
    expect(goalDraftFrom({ id: 'x', title: 'T' })).toMatchObject({ weight: 3, min: '', deadline: null, template_id: 'x' });
  });
});

describe('"Need inspiration?" panel in the goal editor (I-03.12)', () => {
  test('ten ideas for the current value; nothing is shown before the panel opens', async () => {
    renderEditor();
    expect(suggestionsApi.getGoalSuggestionsAPICall).toHaveBeenCalledWith('u1', 'v1', expect.objectContaining({ lang: 'en' }),
      'jwt-token', expect.any(Function), expect.any(Function));
    const toggle = screen.getByRole('button', { name: 'Need inspiration?' });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(suggestionsApi.sendSuggestionEvents).not.toHaveBeenCalled();
    userEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    const list = document.getElementById('goal-inspiration-list');
    expect(within(list).getAllByRole('listitem')).toHaveLength(10);
    expect(sentEvents()).toHaveLength(10);
    expect(sentEvents()[0]).toEqual({ kind: 'goal', event: 'shown', template_id: 'family.idea-1', lang: 'en' });
    expect(await axeViolations(list)).toEqual([]);
  });

  test('one click fills title, targets, importance and the deadline; saving stores template_id and reports it', () => {
    const props = renderEditor();
    props.addGoal.mockImplementation((u, data, t, ok) => ok({ _id: 'new', ...data }));
    userEvent.click(screen.getByRole('button', { name: 'Need inspiration?' }));
    userEvent.click(screen.getByRole('button', { name: /^Have a weekly family dinner/ }));
    expect(screen.getByLabelText('Goal')).toHaveValue('Have a weekly family dinner');
    expect(screen.getByLabelText('Set a deadline')).toBeChecked();
    expect(screen.getByLabelText('Importance: 4')).toHaveValue('4');
    // The user can still edit before saving.
    userEvent.type(screen.getByLabelText('Goal'), ' together');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const sent = props.addGoal.mock.calls[0][1];
    expect(sent).toMatchObject({
      title: 'Have a weekly family dinner together', weight: 4, template_id: 'family.idea-1',
      min: 'Once a month', mid: 'Every other week', max: 'Every week, phones away',
    });
    expect(sent.deadline).toMatch(/^\d{4}-\d{2}-\d{2}/);
    expect(sentEvents()).toContainEqual({ kind: 'goal', event: 'accepted', template_id: 'family.idea-1', lang: 'en' });
  });

  test('Show more reveals the next ideas; Not relevant hides one and sends a dismissal', () => {
    renderEditor();
    userEvent.click(screen.getByRole('button', { name: 'Need inspiration?' }));
    userEvent.click(screen.getByRole('button', { name: 'Show more' }));
    const list = document.getElementById('goal-inspiration-list');
    expect(within(list).getAllByRole('listitem')).toHaveLength(14);
    expect(screen.queryByRole('button', { name: 'Show more' })).not.toBeInTheDocument();
    expect(sentEvents().filter((e) => e.event === 'shown')).toHaveLength(14);
    userEvent.click(screen.getByRole('button', { name: 'Not relevant: Idea 2' }));
    expect(screen.queryByText('Idea 2')).not.toBeInTheDocument();
    expect(sentEvents()).toContainEqual({ kind: 'goal', event: 'dismissed', template_id: 'family.idea-2', lang: 'en' });
  });

  test('no ideas (or a failed request): no panel; editing an existing goal never shows it', () => {
    suggestionsApi.getGoalSuggestionsAPICall.mockImplementation((u, v, o, t, ok, fail) => fail(new Error('x')));
    const { unmount } = render(<GoalEditor value={VALUE} selectedGoal={null} setOpen={vi.fn()} currentGoals={[]}
      addGoal={vi.fn()} setSelectedGoal={vi.fn()} updateGoal={vi.fn()} />);
    expect(screen.queryByRole('button', { name: 'Need inspiration?' })).not.toBeInTheDocument();
    unmount();
    suggestionsApi.getGoalSuggestionsAPICall.mockImplementation((u, v, o, t, ok) => ok(IDEAS));
    const props = renderEditor({ selectedGoal: GOAL });
    expect(screen.queryByRole('button', { name: 'Need inspiration?' })).not.toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateGoal.mock.calls[0][2]).not.toHaveProperty('template_id');
  });

  test('a goal written from scratch has no template_id', () => {
    const props = renderEditor();
    userEvent.type(screen.getByLabelText('Goal'), 'My own goal');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addGoal.mock.calls[0][1]).not.toHaveProperty('template_id');
  });
});
