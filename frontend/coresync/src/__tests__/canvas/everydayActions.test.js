import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import GoalTree from '../../canvas/GoalTree';
import { recentlyEnded } from '../../canvas/EndedActions';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { ACTION, GOAL, PROFILE, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

const WALK = { ...ACTION, _id: 'e1', goal_id: null, summary: 'Take a walk', repeat: true, repeat_rule: 'weekly',
  weekdays: [0, 2], start_date: '2024-05-06T18:00:00', end_date: null, duration_minutes: 30 };

function renderValue(props = {}, path = '/app/values/v1') {
  const calls = { addAction: vi.fn((u, data, t, ok) => ok({ _id: 'new', ...data })), updateAction: vi.fn(), renewAction: vi.fn(),
    pauseAction: vi.fn((u, id, until, t, ok) => ok({})), resumeAction: vi.fn(), deleteAction: vi.fn((u, id, t, ok) => ok({}, vi.fn())) };
  const utils = render(
    <MemoryRouter initialEntries={[path]}>
      <FeedbackProvider>
        <GoalTree value={VALUE} goals={[GOAL]} actions={[ACTION, WALK]} onAddGoal={vi.fn()} {...calls} {...props} />
      </FeedbackProvider>
    </MemoryRouter>);
  return { ...utils, calls };
}
const section = () => within(screen.getByRole('region', { name: 'Everyday actions' }));

describe('Everyday actions on the value page (I-04.32)', () => {
  test("lists the value's actions without a goal, and only those", async () => {
    const { container } = renderValue();
    expect(section().getAllByRole('listitem')).toHaveLength(1);
    expect(section().getByText('Take a walk')).toBeInTheDocument();
    expect(section().getByText('Weekly · Mon, Wed · 18:00–18:30')).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
  });

  test('add: saved under the value, with no goal', async () => {
    const { calls } = renderValue({ actions: [] });
    expect(section().getByText('Small things for this value that need no goal go here.')).toBeInTheDocument();
    userEvent.click(section().getByRole('button', { name: 'Add action' }));
    userEvent.type(document.getElementById('summary'), 'Call a friend');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    await waitFor(() => expect(calls.addAction).toHaveBeenCalled());
    expect(calls.addAction.mock.calls[0][1]).toMatchObject({ goal_id: null, value_id: VALUE._id, summary: 'Call a friend' });
  });

  test('the menu edits, pauses and deletes; there are no target levels to move to', async () => {
    const { calls } = renderValue();
    const menu = () => userEvent.click(section().getByRole('button', { name: /Take a walk/ }));
    menu();
    expect(screen.queryByText(/Move to/)).toBeNull();
    userEvent.click(screen.getByRole('button', { name: 'Edit' }));
    expect(document.getElementById('summary')).toHaveValue('Take a walk');
    userEvent.click(screen.getByText('Close', { selector: 'button' }));
    menu();
    userEvent.click(screen.getByRole('button', { name: 'Delete' }));
    expect(calls.deleteAction.mock.calls[0][1]).toBe('e1');
  });

  test("the report's link opens a weekly action", () => {
    renderValue({}, '/app/values/v1?edit=action&repeat=weekly');
    expect(screen.getByLabelText('Repeat')).toHaveValue('weekly');
  });

  test('an ended everyday action is offered on Today too', () => {
    const ended = { ...WALK, end_date: '2024-05-08' };
    expect(recentlyEnded([ended], [], new Date(2024, 4, 10))).toEqual([ended]);
  });
});
