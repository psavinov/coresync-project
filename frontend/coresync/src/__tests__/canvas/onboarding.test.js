import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import OnboardingWizard, { goalBodyFor, needsOnboarding } from '../../canvas/OnboardingWizard';
import { CanvasProvider, useCanvas } from '../../context/CanvasContext';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import * as valueApi from '../../util/api/value.api';
import * as goalApi from '../../util/api/goal.api';
import * as actionApi from '../../util/api/action.api';
import * as userApi from '../../util/api/user.api';
import * as inboxApi from '../../util/api/inbox.api';
import * as suggestionsApi from '../../util/api/suggestions.api';
import * as analytics from '../../analytics/client';
import { PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../analytics/client', async (importOriginal) => ({ ...(await importOriginal()), trackEvent: vi.fn() }));
vi.mock('../../util/api/value.api', async (importOriginal) => ({
  ...(await importOriginal()), getValueCatalogueAPICall: vi.fn(), addValueAPICall: vi.fn(), updateValueAPICall: vi.fn(),
  archiveValueAPICall: vi.fn(),
}));
vi.mock('../../util/api/goal.api', async (importOriginal) => ({ ...(await importOriginal()), addGoalAPICall: vi.fn(), archiveGoalAPICall: vi.fn() }));
vi.mock('../../util/api/action.api', async (importOriginal) => ({ ...(await importOriginal()), addActionsBatchAPICall: vi.fn() }));
vi.mock('../../util/api/user.api', async (importOriginal) => ({ ...(await importOriginal()), saveOnboardingAPICall: vi.fn() }));
vi.mock('../../util/api/inbox.api', async (importOriginal) => ({ ...(await importOriginal()), updateNotificationPreferencesAPICall: vi.fn() }));
vi.mock('../../util/api/suggestions.api', async (importOriginal) => ({
  ...(await importOriginal()), getGoalIdeasAPICall: vi.fn(), getActionSuggestionsAPICall: vi.fn(), sendSuggestionEvents: vi.fn(),
}));

const CATALOGUE = ['family', 'health', 'growth', 'courage', 'fun', 'faith'].map((key) => ({
  key, template_key: key, title: key[0].toUpperCase() + key.slice(1), category: 'relationships',
  description: `About ${key}`, suggested_color: '#e76f51',
}));
const DINNER = { id: 'family.weekly-dinner', title: 'Have a weekly family dinner', min: 'Once a month', mid: 'Every other week',
  max: 'Every week', horizon: 'ongoing', default_weight: 4 };
const MENU = { id: 'family.weekly-dinner.plan-menu', summary: 'Plan the menu together', target_level: 'min', repeat_rule: 'weekly' };
const CALL = { id: 'family.weekly-dinner.call', summary: 'Call everyone', target_level: 'mid', repeat_rule: null };

let profile;
const setProfile = vi.fn((next) => { profile = next; });

function Wizard() {
  const canvas = useCanvas();
  return <OnboardingWizard values={canvas.values} goals={canvas.goals} loaded addValue={canvas.addValue}
    updateValue={canvas.updateValue} deleteValue={canvas.deleteValue} addGoal={canvas.addGoal} deleteGoal={canvas.deleteGoal}
    addActions={canvas.addActions} />;
}

const renderWizard = () => render(
  <MemoryRouter initialEntries={['/app/welcome']}>
    <FeedbackProvider>
      <CanvasProvider>
        <Routes>
          <Route path="/app/welcome" element={<Wizard />} />
          <Route path="/app" element={<p>Today page</p>} />
        </Routes>
      </CanvasProvider>
    </FeedbackProvider>
  </MemoryRouter>,
);

const saves = () => userApi.saveOnboardingAPICall.mock.calls.map((c) => c[2]);
const heading = () => screen.getByRole('heading', { level: 2 });

beforeEach(() => {
  profile = { ...PROFILE, onboarding: null };
  useAuth.mockImplementation(() => ({ profile, setProfile, entitlements: { features: { 'suggestions.actions': false } } }));
  valueApi.getValueCatalogueAPICall.mockImplementation((lang, q, ok) => ok(CATALOGUE));
  const server = {};
  valueApi.addValueAPICall.mockImplementation((u, data, t, ok) => {
    server[`v-${data.template_key}`] = { ...data, _id: `v-${data.template_key}`, user_id: 'u1' };
    ok(server[`v-${data.template_key}`]);
  });
  valueApi.updateValueAPICall.mockImplementation((u, id, t, data, ok) => ok({ ...server[id], ...data }));
  goalApi.addGoalAPICall.mockImplementation((u, data, t, ok) => ok({ ...data, _id: `g-${data.value_id}` }));
  valueApi.archiveValueAPICall.mockImplementation((u, id, t, ok) => ok({}));
  goalApi.archiveGoalAPICall.mockImplementation((u, id, t, ok) => ok({}));
  actionApi.addActionsBatchAPICall.mockImplementation((u, list, t, ok) => ok(list.map((a, i) => ({ ...a, _id: `a${i}` }))));
  userApi.saveOnboardingAPICall.mockImplementation((u, t, state, ok) => ok({ onboarding: state }));
  suggestionsApi.getGoalIdeasAPICall.mockImplementation((u, valueId, o, t, ok) => ok({ items: valueId === 'v-family' ? [DINNER] : [], ai: null }));
  suggestionsApi.getActionSuggestionsAPICall.mockImplementation((u, goalId, o, t, ok) => ok(goalId === 'g-v-family' ? [CALL, MENU] : []));
});

describe('who sees the wizard (I-04.17)', () => {
  test('new accounts without values, and anyone mid-way; not after done/skip or with values', () => {
    expect(needsOnboarding({ onboarding: null }, [], true)).toBe(true);
    expect(needsOnboarding({ onboarding: null }, [], false)).toBe(false);
    expect(needsOnboarding({ onboarding: null }, [VALUE], true)).toBe(false);
    expect(needsOnboarding({ onboarding: { status: 'in_progress', step: 3 } }, [VALUE], true)).toBe(true);
    expect(needsOnboarding({ onboarding: { status: 'done' } }, [], true)).toBe(false);
    expect(needsOnboarding({ onboarding: { status: 'skipped' } }, [], true)).toBe(false);
    expect(needsOnboarding({}, [], true)).toBe(false);   // a profile cached before the flag existed
  });

  test('a goal pick becomes a create body', () => {
    expect(goalBodyFor(VALUE, { kind: 'own', title: ' Read ' })).toMatchObject({ title: 'Read', value_id: 'v1', weight: 3 });
    expect(goalBodyFor(VALUE, { kind: 'idea', idea: DINNER })).toMatchObject({
      title: DINNER.title, weight: 4, template_id: DINNER.id, min: 'Once a month', deadline: null,
    });
  });
});

describe('onboarding wizard (I-04.17)', () => {
  test('intro → values → importance → goals → actions → Today with a celebration', async () => {
    renderWizard();
    expect(heading()).toHaveTextContent('Welcome to CoreSync');
    expect(screen.getByRole('list', { name: 'Setup progress' }).querySelector('[aria-current="step"]')).toHaveTextContent('Welcome');
    expect(analytics.trackEvent).toHaveBeenCalledWith('onboarding_step_viewed', { step: 'intro' });
    userEvent.click(screen.getByRole('button', { name: "Let's start" }));

    // Values: 3–5 from the catalogue.
    expect(await screen.findByRole('heading', { name: 'What matters most to you?' })).toHaveFocus();
    expect(saves()[0]).toMatchObject({ status: 'in_progress', step: 1 });
    userEvent.click(await screen.findByRole('button', { name: 'Family' }));
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Pick at least 3 values.');
    for (const name of ['Health', 'Growth', 'Courage', 'Fun']) userEvent.click(screen.getByRole('button', { name }));
    userEvent.click(screen.getByRole('button', { name: 'Faith' }));
    expect(screen.getByRole('alert')).toHaveTextContent('You can pick up to 5 values for now.');
    expect(screen.getByRole('button', { name: 'Faith' })).toHaveAttribute('aria-pressed', 'false');
    for (const name of ['Courage', 'Fun']) userEvent.click(screen.getByRole('button', { name }));
    expect(screen.getByText('3 picked (3–5)')).toBeInTheDocument();
    expect(await axeViolations(screen.getByRole('region', { name: 'What matters most to you?' }))).toEqual([]);
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(valueApi.addValueAPICall.mock.calls.map((c) => c[1])).toEqual(['family', 'health', 'growth'].map((key) => expect.objectContaining({
      template_key: key, custom: false, weight: 3, color: '#e76f51',
    })));

    // Importance.
    expect(await screen.findByRole('heading', { name: 'How important is each one?' })).toBeInTheDocument();
    expect(saves()[1]).toMatchObject({ step: 2, value_ids: ['v-family', 'v-health', 'v-growth'] });
    fireEvent.change(screen.getByLabelText('Importance of Family: 3'), { target: { value: '5' } });
    expect(screen.getByLabelText('Importance of Family: 5')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'Pick a goal for each value' });
    expect(valueApi.updateValueAPICall).toHaveBeenCalledTimes(1);
    expect(valueApi.updateValueAPICall.mock.calls[0].slice(1, 4)).toEqual(['v-family', 'jwt-token', { weight: 5 }]);

    // Goals: a suggestion (preselected), your own, or none.
    const family = screen.getByRole('group', { name: 'Family' });
    await waitFor(() => expect(within(family).getByLabelText('Have a weekly family dinner')).toBeChecked());
    const health = screen.getByRole('group', { name: 'Health' });
    await waitFor(() => expect(within(health).getByLabelText('Not now')).toBeChecked());
    userEvent.click(within(health).getByLabelText('My own goal'));
    userEvent.type(within(health).getByLabelText('Your goal for Health'), 'Walk 10k steps');
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'Choose your first steps' });
    expect(goalApi.addGoalAPICall.mock.calls.map((c) => c[1])).toEqual([
      expect.objectContaining({ title: 'Have a weekly family dinner', template_id: 'family.weekly-dinner', value_id: 'v-family', weight: 4 }),
      expect.objectContaining({ title: 'Walk 10k steps', value_id: 'v-health' }),
    ]);
    expect(saves()[3]).toMatchObject({ step: 4, goal_ids: ['g-v-family', 'g-v-health'] });

    // Actions: minimum-level ideas first, the first one ticked.
    const dinner = screen.getByRole('group', { name: 'Have a weekly family dinner' });
    await within(dinner).findByLabelText('Call everyone');
    expect(within(dinner).getAllByRole('checkbox').map((c) => c.labels[0].textContent)).toEqual(['Plan the menu together', 'Call everyone']);
    await waitFor(() => expect(within(dinner).getByLabelText('Plan the menu together')).toBeChecked());
    expect(within(screen.getByRole('group', { name: 'Walk 10k steps' })).getByText(/No ready-made actions/)).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Finish' }));

    expect(await screen.findByText('Today page')).toBeInTheDocument();
    expect(actionApi.addActionsBatchAPICall).toHaveBeenCalledTimes(1);
    expect(actionApi.addActionsBatchAPICall.mock.calls[0][1]).toEqual([expect.objectContaining({
      summary: 'Plan the menu together', goal_id: 'g-v-family', type: 'min', repeat_rule: 'weekly', template_id: MENU.id,
    })]);
    expect(saves().at(-1)).toMatchObject({ status: 'done' });
    expect(analytics.trackEvent).toHaveBeenCalledWith('onboarding_completed', { values: 3, goals: 2, actions: 1, reminder: 'unanswered' });
    expect(await screen.findByText("You're all set! Here's your Today page.")).toBeInTheDocument();
  });

  const toGoals = async () => {
    renderWizard();
    userEvent.click(screen.getByRole('button', { name: "Let's start" }));
    await screen.findByRole('button', { name: 'Family' });
    for (const name of ['Family', 'Health', 'Growth']) userEvent.click(screen.getByRole('button', { name }));
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'How important is each one?' });
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'Pick a goal for each value' });
  };

  test('B-054: first steps are offered on Free (the plan has no action ideas elsewhere)', async () => {
    await toGoals();
    await waitFor(() => expect(within(screen.getByRole('group', { name: 'Family' })).getByLabelText('Have a weekly family dinner')).toBeChecked());
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    const dinner = await screen.findByRole('group', { name: 'Have a weekly family dinner' });
    expect(await within(dinner).findByLabelText('Plan the menu together')).toBeInTheDocument();
    expect(suggestionsApi.getActionSuggestionsAPICall).toHaveBeenCalledWith('u1', 'g-v-family', expect.anything(), expect.anything(),
      expect.any(Function), expect.any(Function));
  });

  test('B-055: a failed goal-ideas request offers Try again, never a silent "Not now"', async () => {
    let fails = true;
    suggestionsApi.getGoalIdeasAPICall.mockImplementation((u, valueId, o, t, ok, fail) => {
      if (valueId === 'v-family' && fails) { fails = false; fail(new Error('limit')); return; }
      ok({ items: valueId === 'v-family' ? [DINNER] : [], ai: null });
    });
    await toGoals();
    const family = screen.getByRole('group', { name: 'Family' });
    expect(await within(family).findByText("We couldn't load ideas for this value.")).toBeInTheDocument();
    expect(within(family).getByLabelText('Not now')).not.toBeChecked();
    userEvent.click(within(family).getByRole('button', { name: 'Try again' }));
    await waitFor(() => expect(within(family).getByLabelText('Have a weekly family dinner')).toBeChecked());
  });

  test('B-056: Back keeps picks and importance, and Next does not make them twice', async () => {
    await toGoals();
    await waitFor(() => expect(within(screen.getByRole('group', { name: 'Family' })).getByLabelText('Have a weekly family dinner')).toBeChecked());
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'Choose your first steps' });
    userEvent.click(screen.getByRole('button', { name: 'Back' }));
    await screen.findByRole('heading', { name: 'Pick a goal for each value' });
    expect(await within(screen.getByRole('group', { name: 'Family' })).findByLabelText('Have a weekly family dinner')).toBeChecked();
    userEvent.click(screen.getByRole('button', { name: 'Back' }));
    await screen.findByRole('heading', { name: 'How important is each one?' });
    fireEvent.change(screen.getByLabelText('Importance of Family: 3'), { target: { value: '5' } });
    userEvent.click(screen.getByRole('button', { name: 'Back' }));
    await screen.findByRole('heading', { name: 'What matters most to you?' });
    expect(screen.getByText('3 picked (3–5)')).toBeInTheDocument();
    expect(await screen.findByRole('button', { name: 'Family' })).toHaveAttribute('aria-pressed', 'true');
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByLabelText('Importance of Family: 5')).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'Pick a goal for each value' });
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'Choose your first steps' });
    expect(valueApi.addValueAPICall).toHaveBeenCalledTimes(3);
    expect(goalApi.addGoalAPICall).toHaveBeenCalledTimes(1);
    expect(goalApi.archiveGoalAPICall).not.toHaveBeenCalled();
    expect(valueApi.archiveValueAPICall).not.toHaveBeenCalled();
  });

  test('B-056: a value dropped after going Back is archived; a changed goal replaces the old one', async () => {
    await toGoals();
    const family = screen.getByRole('group', { name: 'Family' });
    await waitFor(() => expect(within(family).getByLabelText('Have a weekly family dinner')).toBeChecked());
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'Choose your first steps' });
    userEvent.click(screen.getByRole('button', { name: 'Back' }));
    const again = await screen.findByRole('group', { name: 'Family' });
    await within(again).findByLabelText('Have a weekly family dinner');
    userEvent.click(within(again).getByLabelText('My own goal'));
    userEvent.type(within(again).getByLabelText('Your goal for Family'), 'Call mum');
    goalApi.addGoalAPICall.mockImplementation((u, data, t, ok) => ok({ ...data, _id: 'g-own' }));
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'Choose your first steps' });
    expect(goalApi.archiveGoalAPICall.mock.calls.map((c) => c[1])).toEqual(['g-v-family']);
    expect(saves().at(-1)).toMatchObject({ step: 4, goal_ids: ['g-own'] });
    for (const name of ['Pick a goal for each value', 'How important is each one?', 'What matters most to you?']) {
      userEvent.click(screen.getByRole('button', { name: 'Back' }));
      await screen.findByRole('heading', { name });
    }
    userEvent.click(await screen.findByRole('button', { name: 'Growth' }));
    userEvent.click(screen.getByRole('button', { name: 'Courage' }));
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await screen.findByRole('heading', { name: 'How important is each one?' });
    expect(valueApi.archiveValueAPICall.mock.calls.map((c) => c[1])).toEqual(['v-growth']);
    expect(valueApi.addValueAPICall.mock.calls.map((c) => c[1].template_key)).toEqual(['family', 'health', 'growth', 'courage']);
    expect(saves().at(-1)).toMatchObject({ step: 2, value_ids: ['v-family', 'v-health', 'v-courage'] });
  });

  test('Skip setup ends it at once, without a celebration', async () => {
    renderWizard();
    userEvent.click(screen.getByRole('button', { name: 'Skip setup' }));
    expect(await screen.findByText('Today page')).toBeInTheDocument();
    expect(saves()).toEqual([expect.objectContaining({ status: 'skipped' })]);
    expect(screen.queryByText(/You're all set/)).not.toBeInTheDocument();
  });

  test('a reload resumes at the saved step with the values it created', async () => {
    profile = { ...PROFILE, onboarding: { status: 'in_progress', step: 2, value_ids: ['v1', 'v2'], goal_ids: [] } };
    const values = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', weight: 2 }, { ...VALUE, _id: 'v9', title: 'Older' }];
    render(
      <MemoryRouter>
        <FeedbackProvider>
          <OnboardingWizard values={values} goals={[]} loaded addValue={vi.fn()} updateValue={vi.fn()} addGoal={vi.fn()} addActions={vi.fn()} />
        </FeedbackProvider>
      </MemoryRouter>,
    );
    expect(heading()).toHaveTextContent('How important is each one?');
    expect(screen.getByLabelText('Importance of Family: 4')).toBeInTheDocument();
    expect(screen.getByLabelText('Importance of Health: 2')).toBeInTheDocument();
    expect(screen.queryByText(/Older/)).not.toBeInTheDocument();
  });

  test('a failed save keeps the user on the step with the reason', async () => {
    valueApi.addValueAPICall.mockImplementation((u, data, t, ok, fail) => fail(new Error('Server is down')));
    renderWizard();
    userEvent.click(screen.getByRole('button', { name: "Let's start" }));
    await screen.findByRole('button', { name: 'Family' });
    for (const name of ['Family', 'Health', 'Growth']) userEvent.click(screen.getByRole('button', { name }));
    userEvent.click(screen.getByRole('button', { name: 'Next' }));
    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Server is down'));
    expect(heading()).toHaveTextContent('What matters most to you?');
  });

  describe('I-08.22: reminder question on the last step', () => {
    const atLastStep = () => {
      profile = { ...PROFILE, onboarding: { status: 'in_progress', step: 4, value_ids: [], goal_ids: [] } };
      renderWizard();
      return within(screen.getByRole('group', { name: 'Shall we email you your day?' }));
    };
    const finished = () => analytics.trackEvent.mock.calls.filter(([name]) => name === 'onboarding_completed').at(-1)[1];

    test('nothing is preselected; no answer and "Not now" change no preference', async () => {
      const group = atLastStep();
      expect(group.getAllByRole('radio').map((r) => r.checked)).toEqual([false, false]);
      expect(group.queryByLabelText('Time of the email')).toBeNull();
      userEvent.click(group.getByLabelText('Not now'));
      userEvent.click(screen.getByRole('button', { name: 'Finish' }));
      expect(await screen.findByText('Today page')).toBeInTheDocument();
      expect(inboxApi.updateNotificationPreferencesAPICall).not.toHaveBeenCalled();
      expect(finished()).toMatchObject({ reminder: 'none' });
    });

    test('"Email me my day" saves the time and turns reminder emails on', async () => {
      inboxApi.updateNotificationPreferencesAPICall.mockImplementation((u, tk, patch, ok) => ok(patch));
      const group = atLastStep();
      userEvent.click(group.getByLabelText('Email me my day at'));
      fireEvent.change(group.getByLabelText('Time of the email'), { target: { value: '07:15' } });
      userEvent.click(screen.getByRole('button', { name: 'Finish' }));
      expect(await screen.findByText('Today page')).toBeInTheDocument();
      expect(inboxApi.updateNotificationPreferencesAPICall.mock.calls[0].slice(0, 3)).toEqual(['u1', PROFILE.token,
        { morning_summary: '07:15', types: { 'reminder.due': { email: 'instant' } } }]);
      expect(finished()).toMatchObject({ reminder: 'email' });
    });

    test('a failure is said, and setup still finishes', async () => {
      inboxApi.updateNotificationPreferencesAPICall.mockImplementation((u, tk, patch, ok, no) => no({}));
      const group = atLastStep();
      userEvent.click(group.getByLabelText('Email me my day at'));
      userEvent.click(screen.getByRole('button', { name: 'Finish' }));
      expect(await screen.findByText(/We couldn't turn the email on/)).toBeInTheDocument();
      expect(await screen.findByText('Today page')).toBeInTheDocument();
    });
  });
});
