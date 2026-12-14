import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ValueEditor from '../../canvas/ValueEditor';
import { useAuth } from '../../context/AuthContext';
import * as valueApi from '../../util/api/value.api';
import * as reportApi from '../../util/api/report.api';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/value.api');
vi.mock('../../util/api/report.api');

const CATALOGUE = [
  { key: 'family', template_key: 'family', category: 'relationships', title: 'Family', description: 'The fundamental bond of love' },
  { key: 'health', template_key: 'health', category: 'health', title: 'Health', description: 'Physical and mental wellbeing' },
];

beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE });
  // I-03.11: the editor's catalogue grid (search on title and description, like the API).
  valueApi.getValueCatalogueAPICall.mockImplementation((lang, q, ok) => ok(CATALOGUE.filter((e) => !q
    || `${e.title} ${e.description}`.toLowerCase().includes(q.toLowerCase()))));
});

describe('ValueEditor', () => {
  const renderEditor = (overrides = {}) => {
    const props = {
      setOpen: vi.fn(), currentValues: [], addValue: vi.fn(), updateValue: vi.fn(),
      setSelectedValue: vi.fn(), ...overrides,
    };
    render(<ValueEditor {...props} />);
    return props;
  };

  test('loads the localized catalogue as chips grouped by category (I-03.11)', async () => {
    renderEditor({ currentValues: [{ ...VALUE, template_key: 'family' }] });
    expect(valueApi.getValueCatalogueAPICall).toHaveBeenCalledWith('en', '', expect.any(Function), expect.any(Function));
    expect(await screen.findByRole('group', { name: 'Relationships' })).toBeInTheDocument();
    const family = screen.getByRole('button', { name: /^Family/ });
    expect(family).toBeDisabled();                                   // already one of the user's values
    expect(family).toHaveAccessibleName('Family (already added)');
    const health = screen.getByRole('button', { name: 'Health' });
    expect(health).toHaveAttribute('aria-pressed', 'false');
    fireEvent.focus(health);
    expect(screen.getByText('Health: Physical and mental wellbeing')).toBeInTheDocument();
  });

  test('creates a value picked from the catalogue', async () => {
    const props = renderEditor();
    props.addValue.mockImplementation((u, data, t, ok) => ok({ _id: 'new', ...data }));
    userEvent.click(await screen.findByRole('button', { name: 'Health' }));
    expect(screen.getByRole('button', { name: 'Health' })).toHaveAttribute('aria-pressed', 'true');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addValue).toHaveBeenCalledWith('u1', expect.objectContaining({ title: 'Health', custom: false, weight: 3, color: '#E5533D', template_key: 'health' }), 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setSelectedValue).toHaveBeenCalledWith(expect.objectContaining({ _id: 'new' }));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('B-058: a catalogue pick takes its suggested colour unless the user chose one; never white', async () => {
    valueApi.getValueCatalogueAPICall.mockImplementation((lang, q, ok) => ok(CATALOGUE.map((e) => ({ ...e, suggested_color: '#2A9D8F' }))));
    const props = renderEditor();
    props.addValue.mockImplementation((u, data, t, ok, fail) => fail({ message: 'not now' }));   // stays open
    userEvent.click(await screen.findByRole('button', { name: 'Health' }));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addValue.mock.calls[0][1].color).toBe('#2A9D8F');
    userEvent.click(screen.getByRole('button', { name: /More options/ }));   // DS-23: colour is an optional field
    userEvent.click(screen.getByRole('radio', { name: 'Amber' }));
    userEvent.click(screen.getByRole('button', { name: 'Family' }));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addValue.mock.calls[1][1]).toMatchObject({ title: 'Family', color: '#F2A900' });
  });

  test('catalogue search (debounced) asks the API in the UI language', async () => {
    renderEditor();
    await screen.findByRole('button', { name: 'Family' });
    userEvent.type(screen.getByPlaceholderText('Search, e.g. family or health…'), 'wellbeing');
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Family' })).toBeNull());
    expect(screen.getByRole('button', { name: 'Health' })).toBeInTheDocument();
    expect(valueApi.getValueCatalogueAPICall).toHaveBeenLastCalledWith('en', 'wellbeing', expect.any(Function), expect.any(Function));
  });

  test('[I-07.13] at the plan limit a new value shows the upgrade prompt; a LIMIT_REACHED save does too', () => {
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: { features: { 'values.max': 1 },
      upgrades: { 'values.max': { plan: 'advanced', plan_name: 'Advanced', limit: 25 } } } });
    const { unmount } = render(<ValueEditor setOpen={vi.fn()} currentValues={[VALUE]} addValue={vi.fn()}
      updateValue={vi.fn()} setSelectedValue={vi.fn()} />);
    expect(screen.getByRole('note')).toHaveTextContent('Values: up to 1 on your plan. Advanced: up to 25.');
    unmount();
    renderEditor({ selectedValue: VALUE, currentValues: [VALUE] });                  // editing is never limited
    expect(screen.queryByRole('note')).toBeNull();
  });

  test('[I-07.13] a LIMIT_REACHED answer from the server becomes an upgrade prompt', () => {
    const body = { code: 'LIMIT_REACHED', feature: 'values.max', limit: 10, resets_at: null, upgrade: null };
    const props = renderEditor({
      addValue: vi.fn((u, v, t, ok, err) => err({ code: 'LIMIT_REACHED', message: 'x', body, fields: {} })),
    });
    userEvent.click(screen.getByText('Add your own'));
    userEvent.type(screen.getByPlaceholderText('Name your value…'), 'Curiosity');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addValue).toHaveBeenCalled();
    expect(screen.getByRole('note')).toHaveTextContent('Values: up to 10 on your plan.');
    expect(screen.queryByRole('alert')).toBeNull();
  });

  test('creates a custom value with weight', () => {
    const props = renderEditor();
    userEvent.click(screen.getByText('Add your own'));
    userEvent.type(screen.getByPlaceholderText('Name your value…'), 'Curiosity');
    const range = document.querySelector('input[type=range]');
    require('@testing-library/react').fireEvent.change(range, { target: { value: '5' } });
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addValue).toHaveBeenCalledWith('u1', expect.objectContaining({ title: 'Curiosity', custom: true, weight: 5 }), 'jwt-token', expect.any(Function), expect.any(Function));
  });

  test('Save without a title or with a duplicate shows why (I-04.12)', () => {
    const props = renderEditor({ currentValues: [VALUE] });
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(screen.getByRole('alert')).toHaveTextContent('Choose a value from the catalogue.');
    expect(props.addValue).not.toHaveBeenCalled();
    userEvent.click(screen.getByText('Add your own'));
    userEvent.type(screen.getByPlaceholderText('Name your value…'), 'Family');
    expect(screen.getAllByText(/You already have a value with this name/).length).toBeGreaterThan(0);
    expect(screen.getByLabelText('Value')).toHaveAttribute('aria-invalid', 'true');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.addValue).not.toHaveBeenCalled();
  });

  test('colour is chosen from the swatch picker (I-09.03)', () => {
    render(<ValueEditor setOpen={vi.fn()} currentValues={[]} addValue={vi.fn()} setSelectedValue={vi.fn()} />);
    userEvent.click(screen.getByRole('button', { name: /More options/ }));
    expect(within(screen.getByRole('radiogroup', { name: 'Colour' })).getAllByRole('radio')).toHaveLength(12);
    userEvent.click(screen.getByRole('radio', { name: 'Coral' }));
    expect(screen.getByRole('radio', { name: 'Coral' })).toBeChecked();
  });

  test('edit mode saves weight/color and the title as it is', () => {
    const props = renderEditor({ selectedValue: VALUE });
    props.updateValue.mockImplementation((u, id, data, t, ok) => ok({ ...VALUE, ...data }));
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateValue).toHaveBeenCalledWith('u1', 'v1', { color: '#ff0000', weight: 4, title: 'Family', custom: false }, 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('B-057: a value can be renamed; the duplicate check still applies', () => {
    const props = renderEditor({ selectedValue: VALUE, currentValues: [VALUE, { ...VALUE, _id: 'v2', title: 'Health' }] });
    props.updateValue.mockImplementation((u, id, data, t, ok) => ok({ ...VALUE, ...data }));
    const name = screen.getByDisplayValue('Family');
    expect(name).not.toHaveAttribute('readonly');
    userEvent.clear(name);
    userEvent.type(name, 'Health');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateValue).not.toHaveBeenCalled();
    expect(screen.getAllByText(/You already have a value with this name/).length).toBeGreaterThan(0);
    userEvent.clear(name);
    userEvent.type(name, '  Kin ');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateValue).toHaveBeenCalledWith('u1', 'v1', expect.objectContaining({ title: 'Kin' }), 'jwt-token', expect.any(Function), expect.any(Function));
  });

  test('shows fallback errors on create and update', () => {
    const props = renderEditor({ selectedValue: VALUE });
    props.updateValue.mockImplementation((u, id, data, t, ok, err) => err({}));
    vi.spyOn(console, 'log').mockImplementation(() => {});
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(screen.getByText("We couldn't update the value. Please try again later.")).toBeInTheDocument();
  });

  test('shows catalogue loading errors', () => {
    valueApi.getValueCatalogueAPICall.mockImplementation((lang, q, ok, err) => err({ message: 'offline' }));
    renderEditor();
    expect(screen.getByRole('alert')).toHaveTextContent(/couldn.t load the values/);
  });

  test('[FE-07] shows the server error message on create', () => {
    const props = renderEditor();
    props.addValue.mockImplementation((u, d, t, ok, err) => err({ error: 'Bad Request', message: 'Value already exists' }));
    userEvent.click(screen.getByText('Add your own'));
    userEvent.type(screen.getByPlaceholderText('Name your value…'), 'X');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(screen.getByText('Value already exists')).toBeInTheDocument();
  });
});

describe('ValueEditor focus (B-033)', () => {
  const props = { setOpen: vi.fn(), currentValues: [], addValue: vi.fn(), updateValue: vi.fn(), setSelectedValue: vi.fn() };

  test('new: the catalogue search; edit: the dialog', () => {
    const { unmount } = render(<ValueEditor {...props} />);
    expect(document.getElementById('defaultValuesInput')).toHaveFocus();
    unmount();
    render(<ValueEditor {...props} selectedValue={VALUE} />);
    expect(screen.getByRole('dialog')).toHaveFocus();
  });
});
