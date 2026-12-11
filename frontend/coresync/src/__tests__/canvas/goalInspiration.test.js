import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import GoalEditor from '../../canvas/GoalEditor';
import { deadlineForHorizon, goalDraftFrom } from '../../canvas/GoalInspiration';
import { useAuth } from '../../context/AuthContext';
import * as suggestionsApi from '../../util/api/suggestions.api';
import { formatIsoDay } from '../../util/dates';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as analytics from '../../analytics/client';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../analytics/client', async (importOriginal) => ({ ...(await importOriginal()), trackEvent: vi.fn() }));
vi.mock('../../util/api/suggestions.api', async (importOriginal) => ({
  ...(await importOriginal()),
  getGoalIdeasAPICall: vi.fn(),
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
  suggestionsApi.getGoalIdeasAPICall.mockImplementation((u, valueId, opts, token, ok) => ok({ items: IDEAS, ai: null }));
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
    expect(suggestionsApi.getGoalIdeasAPICall).toHaveBeenCalledWith('u1', 'v1', expect.objectContaining({ lang: 'en' }),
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

  test('B-041: the open toggle looks pressed and a "Hide ideas" link in the panel closes it', () => {
    renderEditor();
    const toggle = screen.getByRole('button', { name: 'Need inspiration?' });
    expect(toggle.className).toMatch(/disclosure/);
    userEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-expanded', 'true');
    const panel = document.getElementById('goal-inspiration-list');
    expect(panel.className).toMatch(/disclosure-panel|disclosurePanel/);
    userEvent.click(within(panel).getByRole('button', { name: 'Hide ideas' }));
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(document.getElementById('goal-inspiration-list')).toBeNull();
    userEvent.click(toggle);
    userEvent.click(toggle);                                              // the toggle itself closes it too
    expect(document.getElementById('goal-inspiration-list')).toBeNull();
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
    suggestionsApi.getGoalIdeasAPICall.mockImplementation((u, v, o, t, ok, fail) => fail(new Error('x')));
    const { unmount } = render(<GoalEditor value={VALUE} selectedGoal={null} setOpen={vi.fn()} currentGoals={[]}
      addGoal={vi.fn()} setSelectedGoal={vi.fn()} updateGoal={vi.fn()} />);
    expect(screen.queryByRole('button', { name: 'Need inspiration?' })).not.toBeInTheDocument();
    unmount();
    suggestionsApi.getGoalIdeasAPICall.mockImplementation((u, v, o, t, ok) => ok({ items: IDEAS, ai: null }));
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

describe('AI drafts for a custom value (I-16.07)', () => {
  const AI = {
    use_case: 'custom_value_ideas', kind: 'draft', label: 'ai_suggestion',
    output: { value_id: 'v1', goals: [
      { title: 'Make regular time for Pottery', levels: { min: 'Once a month', mid: 'Every week', max: 'Two or three times a week' },
        actions: [{ summary: 'Block 30 minutes for Pottery in your calendar', target_level: 'min' }] },
      { title: 'Learn something new about Pottery', levels: { min: 'a', mid: 'b', max: 'c' }, actions: [] },
      { title: 'Share Pottery with someone', levels: { min: 'd', mid: 'e', max: 'f' }, actions: [] },
    ] },
  };

  test('labelled drafts appear even with no catalogue ideas; picking one fills the form without a template', () => {
    suggestionsApi.getGoalIdeasAPICall.mockImplementation((u, v, o, t, ok) => ok({ items: [], ai: AI }));
    const props = renderEditor();
    userEvent.click(screen.getByRole('button', { name: 'Need inspiration?' }));
    const list = screen.getByRole('list', { name: 'AI goal ideas for this value' });
    expect(within(list).getAllByRole('listitem')).toHaveLength(3);
    expect(screen.getByText('AI suggestion')).toBeInTheDocument();
    expect(screen.getByText('First step: Block 30 minutes for Pottery in your calendar')).toBeInTheDocument();
    userEvent.click(within(list).getByRole('button', { name: /Make regular time for Pottery/ }));
    expect(screen.getByLabelText('Goal')).toHaveValue('Make regular time for Pottery');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const saved = props.addGoal.mock.calls[0][1];
    expect(saved).toMatchObject({ title: 'Make regular time for Pottery', min: 'Once a month', mid: 'Every week' });
    expect(saved).not.toHaveProperty('template_id');
    expect(sentEvents().filter((e) => e.event === 'accepted')).toEqual([]);
    props.addGoal.mock.calls[0][3]({ ...saved, _id: 'g9' });                 // saved → the AI draft counts as accepted
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_shown', { use_case: 'custom_value_ideas' });
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_accepted', { use_case: 'custom_value_ideas', edited: false });
  });

  test('a resources answer shows the support card, not drafts', () => {
    suggestionsApi.getGoalIdeasAPICall.mockImplementation((u, v, o, t, ok) => ok({ items: [],
      ai: { kind: 'resources', output: { message: 'You are not alone.', resources: [] } } }));
    renderEditor();
    userEvent.click(screen.getByRole('button', { name: 'Need inspiration?' }));
    expect(screen.getByText('You are not alone.')).toBeInTheDocument();
    expect(screen.queryByRole('list', { name: 'AI goal ideas for this value' })).not.toBeInTheDocument();
  });
});
