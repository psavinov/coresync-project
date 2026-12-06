import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import GoalEditor from '../../canvas/GoalEditor';
import { editedSinceDraft } from '../../canvas/GoalSharpen';
import { useAuth } from '../../context/AuthContext';
import * as analytics from '../../analytics/client';
import * as suggestionsApi from '../../util/api/suggestions.api';
import { jsonResponse, PROFILE, VALUE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../analytics/client', async (importOriginal) => ({ ...(await importOriginal()), trackEvent: vi.fn() }));
vi.mock('../../util/api/suggestions.api', async (importOriginal) => ({
  ...(await importOriginal()), getGoalIdeasAPICall: vi.fn(), sendSuggestionEvents: vi.fn(),
}));

const ON = { features: { 'ai.requests_per_day': 20 }, flags: { ai_kill_switch: false }, upgrades: {} };
const DRAFT = {
  use_case: 'goal_sharpening', kind: 'draft', label: 'ai_suggestion',
  output: { title: 'Get healthier', levels: { min: 'Once a week', mid: 'Three times a week', max: 'Most days' },
    actions: [{ summary: 'Pick a time for it', target_level: 'min' }, { summary: 'Start small', target_level: 'min' }],
    note: 'Start with the minimum.' },
};

const renderEditor = () => {
  const props = { value: VALUE, selectedGoal: null, setOpen: vi.fn(), currentGoals: [], addGoal: vi.fn(),
    setSelectedGoal: vi.fn(), updateGoal: vi.fn() };
  render(<GoalEditor {...props} />);
  return props;
};

beforeEach(() => {
  useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true }, entitlements: ON });
  suggestionsApi.getGoalIdeasAPICall.mockImplementation((u, v, o, t, ok) => ok({ items: [], ai: null }));
});

describe('Improve with AI in the goal editor (I-16.06)', () => {
  test('the draft is shown, applied only on "Use this draft", and saved only on Save', async () => {
    fetch.mockReturnValue(jsonResponse(DRAFT));
    const props = renderEditor();
    const improve = screen.getByRole('button', { name: 'Improve with AI' });
    expect(improve).toBeDisabled();                                       // nothing typed yet
    userEvent.type(screen.getByLabelText('Goal'), 'get healthier');
    userEvent.click(improve);
    expect(await screen.findByText('Three times a week')).toBeInTheDocument();
    expect(screen.getByText('AI suggestion')).toBeInTheDocument();
    expect(screen.getByText('Pick a time for it')).toBeInTheDocument();
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ title: 'get healthier', value_id: 'v1' });
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_shown', { use_case: 'goal_sharpening' });
    expect(screen.getByLabelText('Goal')).toHaveValue('get healthier');   // not applied by itself
    expect(props.addGoal).not.toHaveBeenCalled();

    userEvent.click(screen.getByRole('button', { name: 'Use this draft' }));
    expect(screen.getByLabelText('Goal')).toHaveValue('Get healthier');
    expect(props.addGoal).not.toHaveBeenCalled();                          // still nothing created
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const [, saved, , ok] = props.addGoal.mock.calls[0];
    expect(saved).toMatchObject({ title: 'Get healthier', min: 'Once a week', mid: 'Three times a week', max: 'Most days' });
    ok({ ...saved, _id: 'g9' });
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_accepted', { use_case: 'goal_sharpening', edited: false });
  });

  test('dismiss throws the draft away', async () => {
    fetch.mockReturnValue(jsonResponse(DRAFT));
    const props = renderEditor();
    userEvent.type(screen.getByLabelText('Goal'), 'get healthier');
    userEvent.click(screen.getByRole('button', { name: 'Improve with AI' }));
    userEvent.click(await screen.findByRole('button', { name: 'Dismiss' }));
    expect(screen.queryByText('Three times a week')).not.toBeInTheDocument();
    expect(analytics.trackEvent).toHaveBeenCalledWith('ai_draft_dismissed', { use_case: 'goal_sharpening' });
    expect(screen.getByLabelText('Goal')).toHaveValue('get healthier');
    expect(props.addGoal).not.toHaveBeenCalled();
  });

  test('no AI answer in time: catalogue ideas fill the form instead', async () => {
    fetch.mockReturnValue(jsonResponse({ kind: 'fallback', items: [{ id: 'health.run-10k', title: 'Run 10 km', min: 'a', mid: 'b', max: 'c', horizon: 'ongoing' }] }));
    renderEditor();
    userEvent.type(screen.getByLabelText('Goal'), 'get healthier');
    userEvent.click(screen.getByRole('button', { name: 'Improve with AI' }));
    userEvent.click(await screen.findByRole('button', { name: 'Run 10 km' }));
    expect(screen.getByLabelText('Goal')).toHaveValue('Run 10 km');
  });

  test('hidden when AI is not available to the user', () => {
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: ON });
    renderEditor();
    expect(screen.queryByRole('button', { name: 'Improve with AI' })).not.toBeInTheDocument();
  });

  test('edited flag compares the saved goal with the applied draft', () => {
    const draft = { title: 'A', min: 'b', mid: 'c', max: 'd' };
    expect(editedSinceDraft(draft, { ...draft })).toBe(false);
    expect(editedSinceDraft(draft, { ...draft, mid: 'changed' })).toBe(true);
  });
});
