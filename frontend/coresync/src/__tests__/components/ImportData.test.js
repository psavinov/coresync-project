import React from 'react';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import ImportData from '../../components/ImportData';
import { useAuth } from '../../context/AuthContext';
import { jsonResponse, PROFILE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../billing/useSalesOpen', () => ({ useSalesOpen: vi.fn(() => true) }));

const PREVIEW = {
  format: 'coresync_csv',
  summary: { rows: 3, values: 1, goals: 1, actions: 1, existing: 1, invalid: 1 },
  rows: [
    { row: '2', value: 'Health', goal: 'Run 10k', action: 'Run twice a week', status: 'new', creates: ['value', 'goal', 'action'], errors: [] },
    { row: '3', value: 'Family', goal: '', action: '', status: 'existing', creates: [], errors: [] },
    { row: '4', value: 'Fun', goal: '', action: 'Dance', status: 'invalid', creates: [], errors: [{ field: 'goal', code: 'ACTION_WITHOUT_GOAL' }] },
  ],
};
const CSV = 'value,goal,action\nHealth,Run 10k,Run twice a week\n';

beforeEach(() => useAuth.mockReturnValue({ profile: PROFILE }));

function pick(name = 'plan.csv', text = CSV) {
  userEvent.upload(screen.getByLabelText('Choose a file'), new File([text], name, { type: 'text/csv' }));
}

describe('ImportData (I-15.14)', () => {
  test('preview shows each row, then confirm imports the valid ones', async () => {
    fetch.mockReturnValueOnce(jsonResponse(PREVIEW))
      .mockReturnValueOnce(jsonResponse({ ...PREVIEW, created: { values: ['v'], goals: ['g'], actions: ['a'] } }, { status: 201 }));
    render(<ImportData />);
    pick();
    expect(await screen.findByText(/New values: 1 · new goals: 1 · new actions: 1 · already there: 1/)).toBeInTheDocument();
    const [previewUrl, previewInit] = fetch.mock.calls[0];
    expect(previewUrl).toMatch(/\/api\/v1\/users\/u1\/import\/preview$/);
    expect(JSON.parse(previewInit.body)).toEqual({ content: CSV });
    expect(screen.getByText('1 row has a problem and will be skipped.')).toBeInTheDocument();
    const invalid = screen.getByText('Fun › Dance').closest('tr');
    expect(within(invalid).getByText('An action needs a goal on the same row.')).toBeInTheDocument();
    expect(within(invalid).getByText('Skipped')).toBeInTheDocument();

    userEvent.click(screen.getByRole('button', { name: 'Import 3 items' }));
    expect(await screen.findByText('Imported. New values: 1 · new goals: 1 · new actions: 1.')).toBeInTheDocument();
    const [url, init] = fetch.mock.calls[1];
    expect(url).toMatch(/\/api\/v1\/users\/u1\/import$/);
    expect(init.headers['Idempotency-Key']).toBeTruthy();
    expect(screen.queryByRole('table')).toBeNull();
  });

  test('over the values limit: the rows say so and an upgrade button shows (plan 10)', async () => {
    useAuth.mockReturnValue({ profile: PROFILE, entitlements: { features: { 'values.max': 10 },
      upgrades: { 'values.max': { plan: 'advanced', plan_name: 'Advanced', limit: 25 } } } });
    const row = { row: '5', value: 'Art', goal: '', action: '', status: 'invalid', creates: [],
      errors: [{ field: 'value', code: 'VALUES_LIMIT' }] };
    fetch.mockReturnValueOnce(jsonResponse({ ...PREVIEW, rows: [...PREVIEW.rows, row] }));
    render(<ImportData />);
    pick();
    expect(await screen.findByRole('note')).toHaveTextContent('Values: up to 10 on your plan. Advanced: up to 25.');
    expect(screen.getByRole('link', { name: 'Upgrade to Advanced' })).toHaveAttribute('href', '/pricing?plan=advanced');
  });

  test('nothing new: confirm is disabled; cancel clears the preview', async () => {
    fetch.mockReturnValueOnce(jsonResponse({ ...PREVIEW, summary: { ...PREVIEW.summary, values: 0, goals: 0, actions: 0 } }));
    render(<ImportData />);
    pick();
    expect(await screen.findByRole('button', { name: 'Import 0 items' })).toBeDisabled();
    userEvent.click(screen.getByRole('button', { name: 'Cancel' }));
    expect(screen.queryByRole('table')).toBeNull();
  });

  test('an unreadable file shows the server message', async () => {
    fetch.mockReturnValueOnce(jsonResponse({ code: 'UNKNOWN_FORMAT', message: 'x' }, { ok: false, status: 400 }));
    render(<ImportData />);
    pick('notes.txt', 'hello');
    await waitFor(() => expect(screen.getByRole('status')).toHaveClass('text-danger'));
    expect(screen.getByRole('status')).not.toBeEmptyDOMElement();
    expect(screen.queryByRole('table')).toBeNull();
  });

  test('templates link to the API and the section has no axe violations', async () => {
    fetch.mockReturnValueOnce(jsonResponse(PREVIEW));
    const { container } = render(<ImportData />);
    expect(screen.getByRole('link', { name: 'coresync.csv' }).getAttribute('href')).toMatch(/\/api\/v1\/import\/templates\/coresync\.csv$/);
    pick();
    await screen.findByText(/New values: 1/);
    expect(await axeViolations(container)).toEqual([]);
  });
});
