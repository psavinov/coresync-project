import { useState } from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Combobox, { filterOptions } from '../../components/common/Combobox';
import ActionEditor from '../../canvas/ActionEditor';
import { useAuth } from '../../context/AuthContext';
import * as suggestionsApi from '../../util/api/suggestions.api';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/suggestions.api', async (importOriginal) => ({
  ...(await importOriginal()),
  getActionSuggestionsAPICall: vi.fn(),
  sendSuggestionEvents: vi.fn(),
}));

const OPTIONS = [
  { id: 'a', label: 'Pick a date and invite everyone', hint: 'Weekly' },
  { id: 'b', label: 'Plan the menu together' },
  { id: 'c', label: 'Put phones in a basket' },
];

function Harness({ options = OPTIONS, onSelect = vi.fn(), onOpen }) {
  const [text, setText] = useState('Start text');
  return (
    <div role="dialog" aria-label="Dialog" onKeyDown={(event) => { if (event.key === 'Escape') document.title = 'dialog closed'; }}>
      <label htmlFor="cb">Summary</label>
      <Combobox id="cb" value={text} onChange={setText} options={options} onOpen={onOpen}
        onSelect={(option) => { setText(option.label); onSelect(option); }} />
    </div>
  );
}

const input = () => screen.getByRole('combobox', { name: 'Summary' });
const status = () => screen.getByRole('status');

beforeEach(() => { document.title = ''; });

describe('Combobox (I-04.18, APG combobox with listbox popup)', () => {
  test('filters by every word, ignoring case', () => {
    expect(filterOptions(OPTIONS, 'PLAN menu').map((o) => o.id)).toEqual(['b']);
    expect(filterOptions(OPTIONS, '  ')).toHaveLength(3);
  });

  test('closed: aria-expanded false, no active option, nothing announced', () => {
    render(<Harness />);
    expect(input()).toHaveAttribute('aria-expanded', 'false');
    expect(input()).toHaveAttribute('aria-autocomplete', 'list');
    expect(input()).toHaveAttribute('aria-controls', 'cb-listbox');
    expect(input()).not.toHaveAttribute('aria-activedescendant');
    expect(status()).toHaveTextContent('');
  });

  test('Down opens the list with every option (the prefilled text does not filter) and announces the count', async () => {
    const onOpen = vi.fn();
    render(<Harness onOpen={onOpen} />);
    input().focus();
    fireEvent.keyDown(input(), { key: 'ArrowDown' });
    expect(input()).toHaveAttribute('aria-expanded', 'true');
    expect(screen.getAllByRole('option')).toHaveLength(3);
    expect(input()).toHaveAttribute('aria-activedescendant', 'cb-option-0');
    expect(screen.getAllByRole('option')[0]).toHaveAttribute('aria-selected', 'true');
    expect(status()).toHaveTextContent('3 suggestions. Use the up and down arrows to choose.');
    expect(onOpen).toHaveBeenCalledWith(OPTIONS);
    expect(await axeViolations(screen.getByRole('dialog'))).toEqual([]);
  });

  test('arrows wrap around, Enter picks the active option and closes the list', () => {
    const onSelect = vi.fn();
    render(<Harness onSelect={onSelect} />);
    input().focus();
    fireEvent.keyDown(input(), { key: 'ArrowDown' });
    fireEvent.keyDown(input(), { key: 'ArrowUp' });
    expect(input()).toHaveAttribute('aria-activedescendant', 'cb-option-2');
    fireEvent.keyDown(input(), { key: 'ArrowDown' });
    expect(input()).toHaveAttribute('aria-activedescendant', 'cb-option-0');
    fireEvent.keyDown(input(), { key: 'ArrowDown' });
    fireEvent.keyDown(input(), { key: 'Enter' });
    expect(onSelect).toHaveBeenCalledWith(OPTIONS[1]);
    expect(input()).toHaveValue('Plan the menu together');
    expect(input()).toHaveAttribute('aria-expanded', 'false');
    expect(document.activeElement).toBe(input());
  });

  test('typing filters and updates the count; no match says so', () => {
    render(<Harness />);
    userEvent.clear(input());
    userEvent.type(input(), 'phones');
    expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual(['Put phones in a basket']);
    expect(status()).toHaveTextContent('1 suggestion.');
    userEvent.type(input(), ' xyz');
    expect(input()).toHaveAttribute('aria-expanded', 'false');
    expect(status()).toHaveTextContent('No suggestions.');
  });

  test('Escape closes the list without closing the dialog; a second Escape reaches the dialog', () => {
    render(<Harness />);
    input().focus();
    fireEvent.keyDown(input(), { key: 'ArrowDown' });
    fireEvent.keyDown(input(), { key: 'Escape' });
    expect(input()).toHaveAttribute('aria-expanded', 'false');
    expect(document.title).toBe('');
    fireEvent.keyDown(input(), { key: 'Escape' });
    expect(document.title).toBe('dialog closed');
  });

  test('pointer: the button opens the list and a click picks an option; blur closes it', () => {
    const onSelect = vi.fn();
    render(<Harness onSelect={onSelect} />);
    userEvent.click(screen.getByRole('button', { name: 'Show suggestions' }));
    expect(input()).toHaveAttribute('aria-expanded', 'true');
    userEvent.click(screen.getByRole('option', { name: /Pick a date/ }));
    expect(onSelect).toHaveBeenCalledWith(OPTIONS[0]);
    fireEvent.keyDown(input(), { key: 'ArrowDown' });
    fireEvent.blur(input());
    expect(input()).toHaveAttribute('aria-expanded', 'false');
  });

  test('without options it is a plain text box', () => {
    render(<Harness options={[]} />);
    expect(screen.queryByRole('combobox')).not.toBeInTheDocument();
    expect(screen.getByRole('textbox', { name: 'Summary' })).toHaveValue('Start text');
  });
});

describe('action ideas in the action dialog (I-03.13 via I-04.18)', () => {
  const IDEAS = [
    { id: 't.g.call', summary: 'Call grandma', target_level: 'min', repeat_rule: 'weekly' },
    { id: 't.g.trip', summary: 'Plan a trip', target_level: 'max', repeat_rule: null },
  ];

  beforeEach(() => {
    useAuth.mockReturnValue({ profile: PROFILE });
    suggestionsApi.getActionSuggestionsAPICall.mockImplementation((u, g, o, t, ok) => ok(IDEAS));
  });

  test('picking an idea fills the summary and the repeat rule; saving stores template_id and reports it', () => {
    const addAction = vi.fn((u, data, t, ok) => ok({ _id: 'a9', ...data }));
    render(<ActionEditor value={VALUE} goal={GOAL} type="min" setOpen={vi.fn()} addAction={addAction} updateAction={vi.fn()} />, FEEDBACK);
    expect(screen.getByText(/There is 1 suggestion: type, or press the down arrow\./)).toBeInTheDocument();
    const box = screen.getByRole('combobox', { name: 'What will you do?' });
    box.focus();
    fireEvent.keyDown(box, { key: 'ArrowDown' });
    expect(screen.getByRole('option', { name: /Call grandma/ })).toHaveTextContent('Weekly');
    expect(suggestionsApi.sendSuggestionEvents.mock.calls.flatMap((c) => c[2]))
      .toEqual([{ kind: 'action', event: 'shown', template_id: 't.g.call', lang: 'en' }]);
    fireEvent.keyDown(box, { key: 'Enter' });
    expect(box).toHaveValue('Call grandma');
    expect(screen.getByLabelText('Repeat this action')).toBeChecked();
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(addAction.mock.calls[0][1]).toMatchObject({ summary: 'Call grandma', repeat: true, repeat_rule: 'weekly', template_id: 't.g.call' });
    expect(suggestionsApi.sendSuggestionEvents.mock.calls.flatMap((c) => c[2]))
      .toContainEqual({ kind: 'action', event: 'accepted', template_id: 't.g.call', lang: 'en' });
  });

  test('editing an existing action asks for no ideas', () => {
    render(<ActionEditor value={VALUE} goal={GOAL} type="min" setOpen={vi.fn()} addAction={vi.fn()} updateAction={vi.fn()}
      action={{ _id: 'a1', summary: 'Old', type: 'min', repeat: false, start_date: '2024-05-10T09:00:00' }} />, FEEDBACK);
    expect(suggestionsApi.getActionSuggestionsAPICall).not.toHaveBeenCalled();
    expect(screen.queryByRole('combobox', { name: /What will you do/ })).not.toBeInTheDocument();
  });
});
