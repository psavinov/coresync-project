import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import html2pdf from 'html2pdf.js';
import ReportDisplay from '../../canvas/ReportDisplay';
import { generateReportAPICall } from '../../util/api/report.api';
import { GOAL, PROFILE, VALUE } from '../../test-utils';

vi.mock('../../util/api/report.api');
vi.mock('../../context/AuthContext', () => ({ useAuth: () => ({ profile: require('../../test-utils').PROFILE }) }));

const REPORT = {
  values: [
    { ...VALUE, _id: 'v1', title: 'Family', weight: 4 },
    { ...VALUE, _id: 'v2', title: 'Wealth', weight: 2 },
    { ...VALUE, _id: 'v3', title: 'Health', weight: 3 },
    { ...VALUE, _id: 'v4', title: 'Fun', weight: 1 },
  ],
  goals: [
    { ...GOAL, _id: 'g1', value_id: 'v1', weight: 3, title: 'Expired goal' },
    { ...GOAL, _id: 'g2', value_id: 'v3', weight: 3, title: 'No min goal' },
    { ...GOAL, _id: 'g3', value_id: 'v4', weight: 5, title: 'Overweight goal' },
  ],
  values_without_goals: ['v2'],
  expired_goals: ['g1'],
  goals_without_min: ['g2'],
  goals_without_mid: [],
  goals_without_max: ['g2'],
  values_coefficients: { v1: 1, v3: 0, v4: 4 },
  values_with_too_many_goals: ['v1'],
  many_high_priority_goals: true,
  many_low_priority_values: true,
  many_low_priority_goals: true,
};

const renderReport = (report = REPORT) => {
  generateReportAPICall.mockImplementation((u, t, ok) => ok(report));
  const setOpen = vi.fn();
  render(<ReportDisplay setOpen={setOpen} />);
  return setOpen;
};

const rowFor = (title) => screen.getAllByRole('row').find((r) => within(r).queryByText(title));

describe('ReportDisplay', () => {
  test('requests the report for the current user', () => {
    renderReport();
    expect(generateReportAPICall).toHaveBeenCalledWith('u1', 'jwt-token', expect.any(Function), expect.any(Function));
    expect(screen.getByText(`CoreSync Report for ${PROFILE.name}`)).toBeInTheDocument();
  });

  test('scores and explains each value', () => {
    renderReport();
    expect(within(rowFor('Family')).getByText('1.00')).toHaveClass('bg-warning');
    expect(within(rowFor('Family')).getByText(/prioritize more goals/)).toBeInTheDocument();
    expect(within(rowFor('Wealth')).getByText('N/A')).toBeInTheDocument();
    expect(within(rowFor('Wealth')).getByText(/There are no goals for this value/)).toBeInTheDocument();
    expect(within(rowFor('Fun')).getByText('4.00')).toHaveClass('bg-danger');
    expect(within(rowFor('Fun')).getByText(/too much effort/)).toBeInTheDocument();
  });

  test('renders every insight section', () => {
    renderReport();
    expect(screen.getByText('You have some values without corresponding goals')).toBeInTheDocument();
    expect(screen.getByText('You have some values with too many lifetime goals')).toBeInTheDocument();
    expect(screen.getByText('More than 70% of your values are low-priority values')).toBeInTheDocument();
    expect(screen.getByText('You have some goals with missed deadline')).toBeInTheDocument();
    expect(screen.getByText('Expired goal')).toBeInTheDocument();
    expect(screen.getByText('You have some goals with missing acceptance criteria')).toBeInTheDocument();
    const missing = screen.getByText('No min goal').closest('li');
    expect(within(missing).getByText('min.')).toBeInTheDocument();
    expect(within(missing).getByText('max.')).toBeInTheDocument();
    expect(within(missing).queryByText('100%')).toBeNull();
    expect(screen.getByText('More than a half of your goals are high-priority goals')).toBeInTheDocument();
  });

  test('hides sections without findings', () => {
    renderReport({ ...REPORT, values_without_goals: [], expired_goals: [], goals_without_min: [], goals_without_max: [], values_with_too_many_goals: [], many_high_priority_goals: false, many_low_priority_values: false, many_low_priority_goals: false });
    expect(screen.queryByText(/values without corresponding goals/)).toBeNull();
    expect(screen.queryByText(/missed deadline/)).toBeNull();
    expect(screen.queryByText(/missing acceptance criteria/)).toBeNull();
  });

  test('shows errors', () => {
    generateReportAPICall.mockImplementation((u, t, ok, err) => err({ message: 'Report failed' }));
    render(<ReportDisplay setOpen={vi.fn()} />);
    expect(screen.getByText('Report failed')).toBeInTheDocument();
  });

  test('exports to PDF named after the user (html2pdf is loaded on demand)', async () => {
    renderReport();
    userEvent.click(screen.getByText('Save as PDF'));
    await waitFor(() => expect(html2pdf.chain.save).toHaveBeenCalledWith('Ada_Lovelace_coresync_report.pdf'));
    expect(html2pdf.chain.element).toBe(document.getElementById('coresync-report'));
  });

  test('the PDF is captured in the light theme, then the attribute is removed (I-09.22)', async () => {
    let themeAtCapture;
    html2pdf.chain.save.mockImplementation(() => { themeAtCapture = html2pdf.chain.element.getAttribute('data-bs-theme'); });
    renderReport();
    userEvent.click(screen.getByText('Save as PDF'));
    await waitFor(() => expect(html2pdf.chain.save).toHaveBeenCalled());
    expect(themeAtCapture).toBe('light');
    await waitFor(() => expect(document.getElementById('coresync-report')).not.toHaveAttribute('data-bs-theme'));
  });

  test('PDF export failures are reported', async () => {
    html2pdf.chain.save.mockRejectedValueOnce(new Error('canvas tainted'));
    renderReport();
    userEvent.click(screen.getByText('Save as PDF'));
    expect(await screen.findByText('Unable to create the PDF, please try again.')).toBeInTheDocument();
  });

  test('closes', () => {
    const setOpen = renderReport();
    userEvent.click(screen.getByText('Close'));
    expect(setOpen).toHaveBeenCalledWith(false);
  });

  test('[FE-06] a perfectly aligned value (coefficient 0) scores 0.00, not N/A', () => {
    renderReport();
    expect(within(rowFor('Health')).getByText('0.00')).toHaveClass('bg-success');
  });

  test('[FE-06] does not crash when a goal points to a value missing from the report', () => {
    renderReport({ ...REPORT, expired_goals: ['orphan'], goals: [...REPORT.goals, { ...GOAL, _id: 'orphan', value_id: 'deleted' }] });
    expect(screen.getByText('You have some goals with missed deadline')).toBeInTheDocument();
  });

  test('[FE-06] copy has no typos ("arw")', () => {
    renderReport();
    expect(screen.queryByText(/arw low-priority/)).toBeNull();
  });
});

describe('ReportDisplay loading state', () => {
  test('shows a spinner until the report arrives', async () => {
    let resolve;
    generateReportAPICall.mockImplementation((u, t, ok) => { resolve = ok; });
    render(<ReportDisplay setOpen={vi.fn()} />);
    expect(screen.getByText('Loading...')).toBeInTheDocument();
    resolve(REPORT);
    await waitFor(() => expect(screen.queryByText('Loading...')).toBeNull());
  });
});
