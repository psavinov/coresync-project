import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { BestMoves, Simulator, changesFrom, moveLink } from '../../report/WhatIf';
import { useAuth } from '../../context/AuthContext';
import { useEntitlement } from '../../context/useEntitlement';
import { PROFILE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';
import * as reportApi from '../../util/api/report.api';
import { trackEvent } from '../../analytics/client';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../context/useEntitlement', () => ({ useEntitlement: vi.fn() }));
vi.mock('../../util/api/report.api');
vi.mock('../../analytics/client', () => ({ trackEvent: vi.fn() }));

const VALUES = [{ _id: 'v1', title: 'Health', weight: 5 }, { _id: 'v2', title: 'Career', weight: 2 }, { _id: 'v3', title: 'Art', weight: 3 }];
const GOALS = [{ _id: 'g1', value_id: 'v1', weight: 2 }, { _id: 'g1b', value_id: 'v1', weight: 5 }, { _id: 'g2', value_id: 'v2' },
  { _id: 'g3', value_id: 'v3', achieved: true }];
const MOVES = [
  { code: 'MOVE_ADD_WEEKLY_ACTION', value_id: 'v1', goal_id: 'g1b', from: 72, to: 79 },
  { code: 'MOVE_PAUSE_ACTION', value_id: 'v2', goal_id: 'g2', action_id: 'a2', title: 'Emails', from: 72, to: 76 },
];

beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE });
  useEntitlement.mockReturnValue(true);
});

const wrap = (ui) => render(<MemoryRouter>{ui}</MemoryRouter>);

describe('Biggest moves (RP-04)', () => {
  test('each move says what to do, the score it leads to, and opens the editor', async () => {
    wrap(<BestMoves moves={MOVES} values={VALUES} />);
    const card = within(screen.getByRole('region', { name: 'Biggest moves' }));
    const items = card.getAllByRole('listitem');
    expect(items[0]).toHaveTextContent('Plan one more weekly action for Health: 72 → 79');
    expect(within(items[0]).getByRole('link', { name: 'Plan it' })).toHaveAttribute('href', '/app/goals/g1b?edit=action&repeat=weekly');
    expect(items[1]).toHaveTextContent('Pause “Emails” (Career) for now: 72 → 76');
    expect(within(items[1]).getByRole('link', { name: 'Open the goal' })).toHaveAttribute('href', '/app/goals/g2');
    expect(card.getByText(/It isn’t a grade\./)).toBeInTheDocument();
    await userEvent.click(within(items[0]).getByRole('link'));
    expect(trackEvent).toHaveBeenCalledWith('report_move_clicked', { type: 'add_weekly_action' });
  });

  test('no moves: says the plan already matches; an old payload shows no card; deleted values are skipped', () => {
    const { unmount } = wrap(<BestMoves moves={[]} values={VALUES} />);
    expect(screen.getByText(/already match/)).toBeInTheDocument();
    unmount();
    const { container } = wrap(<BestMoves values={VALUES} />);
    expect(container).toBeEmptyDOMElement();
    wrap(<BestMoves moves={[{ ...MOVES[0], value_id: 'gone' }]} values={VALUES} />);
    expect(screen.getByText(/already match/)).toBeInTheDocument();
    expect(moveLink(MOVES[1])).toBe('/app/goals/g2');
  });
});

describe('Try it yourself (RP-04)', () => {
  test('changesFrom: only real changes, one add per extra weekly action', () => {
    expect(changesFrom(VALUES, { v1: 5, v2: 4 }, { v3: 2 })).toEqual([
      { type: 'set_value_weight', value_id: 'v2', weight: 4 },
      { type: 'add_weekly_action', value_id: 'v3' }, { type: 'add_weekly_action', value_id: 'v3' },
    ]);
  });

  test('changing a control asks the server (debounced) and announces the score; apply links; reset', async () => {
    reportApi.simulateReportAPICall.mockImplementation((u, changes, tk, ok) => ok({
      alignment: 81, current: 72,
      by_value: { v1: { importance: 0.4, effort: 0.4, status: 'aligned', points_lost: 0, direction: 'aligned' },
        v2: { importance: 0.3, effort: 0.5, status: 'over_invested', points_lost: 10, direction: 'over' },
        v3: { importance: 0.3, effort: 0.1, status: 'needs_attention', points_lost: 9, direction: 'under' } },
    }));
    const user = userEvent;
    wrap(<Simulator values={VALUES} goals={GOALS} current={72} />);
    await user.click(screen.getByText('Try it yourself'));
    expect(screen.getByLabelText('Extra weekly actions for Art')).toBeEnabled();        // no open goal: an everyday action
    await user.selectOptions(screen.getByLabelText('Importance of Career'), '4');
    await user.selectOptions(screen.getByLabelText('Extra weekly actions for Health'), '1');
    expect(await screen.findByText('This would make it 81 (now 72).')).toHaveAttribute('aria-live', 'polite');
    expect(reportApi.simulateReportAPICall).toHaveBeenLastCalledWith('u1', [
      { type: 'add_weekly_action', value_id: 'v1' }, { type: 'set_value_weight', value_id: 'v2', weight: 4 },
    ], PROFILE.token, expect.any(Function), expect.any(Function));
    expect(trackEvent).toHaveBeenCalledWith('report_simulator_used', {});
    expect(trackEvent.mock.calls.filter(([name]) => name === 'report_simulator_used')).toHaveLength(1);
    expect(screen.getByRole('row', { name: /Career/ })).toHaveTextContent('Over-invested');
    expect(screen.getByRole('link', { name: 'Set the importance of Career to 4' })).toHaveAttribute('href', '/app/values');
    expect(screen.getByRole('link', { name: 'Plan 1 weekly action for Health' })).toHaveAttribute('href', '/app/goals/g1b?edit=action&repeat=weekly');
    await user.click(screen.getByRole('button', { name: 'Reset' }));
    expect(screen.getByLabelText('Importance of Career')).toHaveValue('2');
    expect(screen.getByText('Change something above to see the score.')).toBeInTheDocument();
  });

  test('[I-04.32] without a goal the links go to the value page', () => {
    expect(moveLink({ code: 'MOVE_ADD_WEEKLY_ACTION', value_id: 'v3', goal_id: null })).toBe('/app/values/v3?edit=action&repeat=weekly');
    expect(moveLink({ code: 'MOVE_PAUSE_ACTION', value_id: 'v3', goal_id: null })).toBe('/app/values/v3');
  });

  test('gated plans see the upgrade prompt, no controls', async () => {
    useEntitlement.mockReturnValue(false);
    wrap(<Simulator values={VALUES} goals={GOALS} current={72} />);
    expect(screen.queryByLabelText('Importance of Health')).toBeNull();
    expect(screen.getByText(/Trying changes in the report/)).toBeInTheDocument();
  });

  test('no axe violations (open)', async () => {
    const { container } = wrap(<><BestMoves moves={MOVES} values={VALUES} /><Simulator values={VALUES} goals={GOALS} current={72} /></>);
    container.querySelector('details').open = true;
    expect(await axeViolations(container)).toEqual([]);
  });
});
