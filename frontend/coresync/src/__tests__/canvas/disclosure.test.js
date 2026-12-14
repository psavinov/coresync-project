import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import GoalEditor from '../../canvas/GoalEditor';
import ValueEditor, { freeColor } from '../../canvas/ValueEditor';
import { nextFullHour } from '../../canvas/ActionEditor';
import MoreOptions from '../../components/common/MoreOptions';
import { VALUE_PALETTE } from '../../styles/palette';
import { useAuth } from '../../context/AuthContext';
import { PROFILE, VALUE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

describe('Progressive disclosure (DS-23)', () => {
  test('MoreOptions: collapsed with a summary, remembered per user', () => {
    const { unmount } = render(<MoreOptions name="x" summary="Colour"><label>Inside<input /></label></MoreOptions>);
    const toggle = screen.getByRole('button', { name: /More options/ });
    expect(toggle).toHaveAttribute('aria-expanded', 'false');
    expect(toggle).toHaveTextContent('Colour');
    expect(screen.getByLabelText('Inside')).not.toBeVisible();
    userEvent.click(toggle);
    expect(screen.getByLabelText('Inside')).toBeVisible();
    unmount();
    render(<MoreOptions name="x"><label>Inside<input /></label></MoreOptions>);
    expect(screen.getByRole('button', { name: /Fewer options/ })).toHaveAttribute('aria-expanded', 'true');
  });

  test('forceOpen shows the fields (e.g. an error inside)', () => {
    render(<MoreOptions name="y" forceOpen><label>Inside<input /></label></MoreOptions>);
    expect(screen.getByLabelText('Inside')).toBeVisible();
  });

  test('freeColor picks the first palette colour no value uses', () => {
    expect(freeColor([])).toBe(VALUE_PALETTE[0].hex);
    expect(freeColor([{ color: VALUE_PALETTE[0].hex.toLowerCase() }])).toBe(VALUE_PALETTE[1].hex);
  });

  test('a value is created with one typed field: colour auto, importance 3', () => {
    const addValue = vi.fn();
    render(<ValueEditor setOpen={vi.fn()} currentValues={[{ _id: 'a', title: 'X', color: VALUE_PALETTE[0].hex }]}
      addValue={addValue} setSelectedValue={vi.fn()} />);
    userEvent.click(screen.getByRole('radio', { name: /Add your own/ }));
    userEvent.type(screen.getByRole('textbox'), 'Calm');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(addValue.mock.calls[0][1]).toMatchObject({ title: 'Calm', color: VALUE_PALETTE[1].hex, weight: 3 });
  });

  test('a goal is created with one typed field; targets are on the same form', () => {
    const addGoal = vi.fn();
    render(<GoalEditor value={VALUE} setOpen={vi.fn()} currentGoals={[]} addGoal={addGoal} setSelectedGoal={vi.fn()} updateGoal={vi.fn()} />);
    expect(screen.queryByRole('tab')).toBeNull();
    expect(screen.getByLabelText('Minimum')).toBeVisible();
    expect(screen.queryByLabelText('Stretch')).toBeNull();
    userEvent.type(screen.getByPlaceholderText('Describe your goal…'), 'Read');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(addGoal.mock.calls[0][1]).toMatchObject({ title: 'Read', weight: 3, deadline: null });
  });

  test('opened on targets, all levels show', () => {
    render(<GoalEditor value={VALUE} selectedGoal={{ _id: 'g', title: 'G', weight: 3 }} initialSection="measurements"
      setOpen={vi.fn()} currentGoals={[]} addGoal={vi.fn()} setSelectedGoal={vi.fn()} updateGoal={vi.fn()} />);
    expect(screen.getByLabelText('Stretch')).toBeVisible();
  });

  test('a new action defaults to the next full hour', () => {
    expect(nextFullHour(new Date(2024, 4, 10, 14, 20))).toEqual(new Date(2024, 4, 10, 15, 0));
    expect(nextFullHour(new Date(2024, 4, 10, 23, 30))).toEqual(new Date(2024, 4, 11, 0, 0));
  });
});
