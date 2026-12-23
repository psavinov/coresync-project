import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { subDays } from 'date-fns';
import EndedActions, { recentlyEnded } from '../../canvas/EndedActions';
import { CanvasProvider, useCanvas } from '../../context/CanvasContext';
import { useAuth } from '../../context/AuthContext';
import { ACTION, GOAL, jsonResponse, PROFILE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';
import { axeViolations } from '../../test-utils/axe';
import { toApiDate } from '../../util/dates';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const ended = (days, extra) => ({ ...ACTION, repeat: true, repeat_rule: 'daily', end_date: toApiDate(subDays(new Date(), days)), ...extra });

beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

describe('Ended actions (I-04.28)', () => {
  test('only repeats of open goals that ended in the last 14 days, latest first', () => {
    const actions = [ended(10), ended(1, { _id: 'a2' }), ended(0, { _id: 'today' }), ended(15, { _id: 'old' }),
      ended(3, { _id: 'other', goal_id: 'done' }), { ...ACTION, _id: 'once' }, ended(2, { _id: 'open', end_date: null })];
    expect(recentlyEnded(actions, [GOAL, { ...GOAL, _id: 'done', achieved: true }]).map((a) => a._id)).toEqual(['a2', 'a1']);
  });

  test('nothing ended: no section', () => {
    render(<EndedActions actions={[ACTION]} goals={[GOAL]} renewAction={vi.fn()} />, FEEDBACK);
    expect(screen.queryByRole('heading', { name: 'Ended recently' })).not.toBeInTheDocument();
  });

  test('Renew asks the server, takes its answer into the canvas and says so', async () => {
    fetch.mockImplementation((url) => jsonResponse(url.endsWith('/renew') ? { ...ended(5), end_date: null, version: 1 } : [ended(5)]));
    const onRenewed = vi.fn();
    const Page = () => {
      const { actions, getActions, renewAction } = useCanvas();
      return (
        <>
          <button type="button" onClick={() => getActions('u1', 'jwt-token', () => {}, () => {})}>load</button>
          <EndedActions actions={actions} goals={[GOAL]} renewAction={renewAction} onRenewed={onRenewed} />
        </>
      );
    };
    const { container } = render(<CanvasProvider><Page /></CanvasProvider>, FEEDBACK);
    userEvent.click(screen.getByRole('button', { name: 'load' }));
    expect(await screen.findByRole('heading', { name: 'Ended recently' })).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);
    userEvent.click(screen.getByRole('button', { name: 'Renew Call mom' }));
    expect(await screen.findByText('“Call mom” goes on from today, with no end date.')).toBeInTheDocument();
    const [url, init] = fetch.mock.calls.pop();
    expect(url).toBe('http://api.test/api/v1/users/u1/actions/a1/renew');
    expect(init.method).toBe('POST');
    await waitFor(() => expect(screen.queryByRole('heading', { name: 'Ended recently' })).not.toBeInTheDocument());
    expect(onRenewed).toHaveBeenCalled();
  });

  test('a failure keeps the action listed and says so', async () => {
    const renewAction = vi.fn((u, id, token, ok, fail) => fail({ status: 500 }));
    render(<EndedActions actions={[ended(5)]} goals={[GOAL]} renewAction={renewAction} />, FEEDBACK);
    userEvent.click(screen.getByRole('button', { name: 'Renew Call mom' }));
    expect(await screen.findByText(/couldn't renew the action/)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Renew Call mom' })).toBeInTheDocument();
  });
});
