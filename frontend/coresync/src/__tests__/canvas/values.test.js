import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ValueCard from '../../canvas/ValueCard';
import ValuesDisplay from '../../canvas/ValuesDisplay';
import ValueEditor from '../../canvas/ValueEditor';
import ToolbarBreadcrumb from '../../canvas/ToolbarBreadcrumb';
import CanvasToolbar from '../../canvas/CanvasToolbar';
import { useAuth } from '../../context/AuthContext';
import * as valueApi from '../../util/api/value.api';
import * as reportApi from '../../util/api/report.api';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/value.api');
vi.mock('../../util/api/report.api');

const DEFAULTS = [
  { _id: 'd1', title: 'Family', description: 'The fundamental bond of love' },
  { _id: 'd2', title: 'Health', description: 'Physical and mental wellbeing' },
];
const CATALOGUE = [
  { key: 'family', template_key: 'family', category: 'relationships', title: 'Family', description: 'The fundamental bond of love' },
  { key: 'health', template_key: 'health', category: 'health', title: 'Health', description: 'Physical and mental wellbeing' },
];

beforeEach(() => {
  useAuth.mockReturnValue({ profile: PROFILE });
  valueApi.getDefaultValuesAPICall.mockImplementation((ok) => ok(DEFAULTS));
  // I-03.11: the editor's catalogue grid (search on title and description, like the API).
  valueApi.getValueCatalogueAPICall.mockImplementation((lang, q, ok) => ok(CATALOGUE.filter((e) => !q
    || `${e.title} ${e.description}`.toLowerCase().includes(q.toLowerCase()))));
});

describe('ValueCard', () => {
  const renderCard = (overrides = {}) => {
    const props = {
      value: VALUE, selectedValue: null, setSelectedValue: vi.fn(), updateValue: vi.fn(),
      deleteValue: vi.fn(), setOpenGoals: vi.fn(), goalsCount: 2,
      defaultValue: DEFAULTS[0], coordinates: [20, 40], ...overrides,
    };
    const utils = render(<ValueCard {...props} />, FEEDBACK);
    return { props, ...utils };
  };

  test('renders title, weight, goal count and position', () => {
    const { container } = renderCard();
    expect(screen.getByText('Family')).toBeInTheDocument();
    expect(screen.getByText('4')).toBeInTheDocument();
    expect(screen.getByText(/2 goals/)).toBeInTheDocument();
    const node = container.querySelector('.canvas-value-node');
    expect(node).toHaveStyle({ left: '20px', top: '40px' });
    expect(node.style.getPropertyValue('--value-fill')).toBe('#ff0000');          // fill: stored colour (I-09.17)
    expect(node.style.getPropertyValue('--value-color')).toBe('#FF0000');         // accent: already >= 3:1 on white
  });

  test('clicking the card selects the value', () => {
    const { props, container } = renderCard();
    userEvent.click(container.querySelector('.canvas-value-node'));
    expect(props.setSelectedValue).toHaveBeenCalledWith(VALUE);
  });

  test('already selected value is not re-selected and is highlighted', () => {
    const { props, container } = renderCard({ selectedValue: VALUE });
    userEvent.click(container.querySelector('.canvas-value-node'));
    expect(props.setSelectedValue).not.toHaveBeenCalled();
    expect(container.querySelector('.canvas-value-node')).toHaveClass('selected-value');
  });

  test('open-goals icon opens goals without selecting via card click', () => {
    const { props, container } = renderCard();
    userEvent.click(container.querySelector('.cs-icon-arrow-out'));
    expect(props.setOpenGoals).toHaveBeenCalledWith(true);
    expect(props.setSelectedValue).not.toHaveBeenCalled();
  });

  test('delete is soft: no confirmation, a toast offers Undo (I-04.06)', async () => {
    const { props, container } = renderCard();
    const undo = vi.fn((done) => done());
    props.deleteValue.mockImplementation((u, v, t, ok) => ok({}, undo));
    userEvent.click(container.querySelector('.cs-icon-trash'));
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(props.deleteValue).toHaveBeenCalledWith('u1', 'v1', 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setSelectedValue).toHaveBeenCalledWith(null);
    expect(screen.getByText("Deleted 'Family' and its goals.")).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Undo' }));
    expect(undo).toHaveBeenCalled();
    expect(await screen.findByText('Restored.')).toBeInTheDocument();
  });

  test('delete errors are shown as an error toast', async () => {
    const { props, container } = renderCard();
    props.deleteValue.mockImplementation((u, v, t, ok, err) => err({ message: 'Server is down.' }));
    userEvent.click(container.querySelector('.cs-icon-trash'));
    expect(await screen.findByText('Server is down.')).toBeInTheDocument();
  });

  test('edit opens the editor in edit mode', () => {
    const { container } = renderCard();
    userEvent.click(container.querySelector('.cs-icon-edit'));
    expect(screen.getByDisplayValue('Family')).toHaveAttribute('readonly');
  });

  test('custom values have no catalogue tooltip icon', () => {
    const { container } = renderCard({ value: { ...VALUE, custom: true } });
    expect(container.querySelector('.cs-icon-help')).toBeNull();
  });
});

describe('ValuesDisplay', () => {
  const props = () => ({
    values: [], goals: [], selectedValue: null, setSelectedValue: vi.fn(), addValue: vi.fn(),
    updateValue: vi.fn(), deleteValue: vi.fn(), setOpenGoals: vi.fn(),
  });

  test('empty state offers to create a value', () => {
    render(<ValuesDisplay {...props()} />);
    userEvent.click(screen.getByText('Add a value'));
    expect(screen.getByText('New value')).toBeInTheDocument();
  });

  test('renders one card per value with its goal count', () => {
    const p = props();
    p.values = [{ ...VALUE, coordinates: [0, 0] }, { ...VALUE, _id: 'v2', title: 'Health', coordinates: [170, 0] }];
    p.goals = [GOAL, { ...GOAL, _id: 'g2' }];
    render(<ValuesDisplay {...p} />);
    expect(screen.getByText('Family')).toBeInTheDocument();
    expect(screen.getByText('Health')).toBeInTheDocument();
    expect(screen.getByText(/2 goals/)).toBeInTheDocument();
    expect(screen.getByText(/0 goals/)).toBeInTheDocument();
  });

  test('opening goals from a card selects that value', () => {
    const p = props();
    p.values = [{ ...VALUE, coordinates: [0, 0] }];
    const { container } = render(<ValuesDisplay {...p} />);
    userEvent.click(container.querySelector('.cs-icon-arrow-out'));
    expect(p.setSelectedValue).toHaveBeenCalledWith(expect.objectContaining({ _id: 'v1' }));
    expect(p.setOpenGoals).toHaveBeenCalledWith(true);
  });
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
    expect(props.addValue).toHaveBeenCalledWith('u1', expect.objectContaining({ title: 'Health', custom: false, weight: 1, color: '#ffffff', template_key: 'health' }), 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setSelectedValue).toHaveBeenCalledWith(expect.objectContaining({ _id: 'new' }));
    expect(props.setOpen).toHaveBeenCalledWith(false);
  });

  test('catalogue search (debounced) asks the API in the UI language', async () => {
    renderEditor();
    await screen.findByRole('button', { name: 'Family' });
    userEvent.type(screen.getByPlaceholderText('Search, e.g. family or health…'), 'wellbeing');
    await waitFor(() => expect(screen.queryByRole('button', { name: 'Family' })).toBeNull());
    expect(screen.getByRole('button', { name: 'Health' })).toBeInTheDocument();
    expect(valueApi.getValueCatalogueAPICall).toHaveBeenLastCalledWith('en', 'wellbeing', expect.any(Function), expect.any(Function));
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
    expect(within(screen.getByRole('radiogroup', { name: 'Colour' })).getAllByRole('radio')).toHaveLength(12);
    userEvent.click(screen.getByRole('radio', { name: 'Coral' }));
    expect(screen.getByRole('radio', { name: 'Coral' })).toBeChecked();
  });

  test('edit mode updates weight/color but keeps the title', () => {
    const props = renderEditor({ selectedValue: VALUE });
    props.updateValue.mockImplementation((u, id, data, t, ok) => ok({ ...VALUE, ...data }));
    expect(screen.getByDisplayValue('Family')).toHaveAttribute('readonly');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(props.updateValue).toHaveBeenCalledWith('u1', 'v1', { color: '#ff0000', weight: 4, title: 'Family', custom: false }, 'jwt-token', expect.any(Function), expect.any(Function));
    expect(props.setOpen).toHaveBeenCalledWith(false);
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

describe('ToolbarBreadcrumb', () => {
  const setters = () => ({ setSelectedValue: vi.fn(), setSelectedGoal: vi.fn(), setOpenGoals: vi.fn(), setOpenActions: vi.fn() });

  test('root level shows only Values', () => {
    render(<ToolbarBreadcrumb {...setters()} />);
    expect(screen.getByText('Values')).toBeInTheDocument();
    expect(screen.queryByText('Goals')).toBeNull();
  });

  test('value + goals level', () => {
    render(<ToolbarBreadcrumb {...setters()} selectedValue={VALUE} openGoals />);
    expect(screen.getByText('Family')).toBeInTheDocument();
    expect(screen.getByText('Goals')).toBeInTheDocument();
  });

  test('goal level and navigation', () => {
    const s = setters();
    render(<ToolbarBreadcrumb {...s} selectedValue={VALUE} selectedGoal={GOAL} openGoals />);
    expect(screen.getByText('Weekly dinner')).toBeInTheDocument();
    userEvent.click(screen.getByText('Goals'));
    expect(s.setSelectedGoal).toHaveBeenCalledWith(null);
    userEvent.click(screen.getByText('Family'));
    expect(s.setOpenGoals).toHaveBeenCalledWith(false);
    userEvent.click(screen.getByText('Values'));
    expect(s.setSelectedValue).toHaveBeenCalledWith(null);
  });
});

describe('CanvasToolbar', () => {
  const props = (overrides = {}) => ({
    selectedValue: null, selectedGoal: null, setOpenGoals: vi.fn(), openGoals: false,
    setSelectedValue: vi.fn(), setSelectedGoal: vi.fn(), values: [], addValue: vi.fn(),
    goals: [], addGoal: vi.fn(), updateGoal: vi.fn(), ...overrides,
  });

  test('"Add value" opens the value editor', () => {
    render(<CanvasToolbar {...props()} />);
    userEvent.click(screen.getByText('Add ▾'));
    userEvent.click(screen.getByText('Add value'));
    expect(screen.getByText('New value')).toBeInTheDocument();
  });

  test('"Show goals" is offered once a value is selected', () => {
    const p = props({ selectedValue: VALUE });
    render(<CanvasToolbar {...p} />);
    userEvent.click(screen.getByText('Add ▾'));
    userEvent.click(screen.getByText('Show goals'));
    expect(p.setOpenGoals).toHaveBeenCalledWith(true);
  });

  test('"Add goal" and "Add child goal" open the goal editor', () => {
    render(<CanvasToolbar {...props({ selectedValue: VALUE, openGoals: true, selectedGoal: GOAL })} />);
    userEvent.click(screen.getByText('Add ▾'));
    userEvent.click(screen.getByText('Add sub-goal'));
    expect(screen.getByText('New goal')).toBeInTheDocument();
  });

  test('report button opens the report', async () => {
    reportApi.generateReportAPICall.mockImplementation(() => {});
    render(<CanvasToolbar {...props()} />);
    userEvent.click(screen.getByText('My report'));
    await waitFor(() => expect(screen.getByText(`Report for ${PROFILE.name}`)).toBeInTheDocument());
  });
});
