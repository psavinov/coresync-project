import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import CalendarFeed from '../../components/CalendarFeed';
import { useAuth } from '../../context/AuthContext';
import * as api from '../../util/api/calendar.api';
import { FEEDBACK } from '../../test-utils/feedback';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/calendar.api', async (importOriginal) => ({
  ...(await importOriginal()),
  getCalendarFeedAPICall: vi.fn(), createCalendarFeedAPICall: vi.fn(), revokeCalendarFeedAPICall: vi.fn(),
}));

const URL1 = 'https://api.example.com/api/v1/calendar/tok-one.ics';
const URL2 = 'https://api.example.com/api/v1/calendar/tok-two.ics';
const OFF = { enabled: false, url: null, created_at: null, last_fetched_at: null };
const on = (url) => ({ enabled: true, url, created_at: '2026-12-01T10:00:00Z', last_fetched_at: null });

beforeEach(() => {
  vi.resetAllMocks();
  useAuth.mockReturnValue({ profile: { _id: 'u1', token: 'tok' } });
});

const confirmDialog = async (name) => {
  const dialog = await screen.findByRole('dialog');
  userEvent.click(within(dialog).getByRole('button', { name }));
};

describe('Calendar subscription (I-15.08)', () => {
  test('create, copy, open via webcal, regenerate and turn off', async () => {
    const writeText = vi.fn(() => Promise.resolve());
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
    api.getCalendarFeedAPICall.mockResolvedValue(OFF);
    api.createCalendarFeedAPICall.mockResolvedValueOnce(on(URL1)).mockResolvedValueOnce(on(URL2));
    api.revokeCalendarFeedAPICall.mockResolvedValue(undefined);
    const { container } = render(<CalendarFeed />, FEEDBACK);

    userEvent.click(await screen.findByRole('button', { name: 'Get calendar link' }));
    const field = await screen.findByLabelText('Your private calendar link');
    expect(field).toHaveValue(URL1);
    expect(screen.getByRole('button', { name: 'Open in calendar app' })).toHaveAttribute('href', 'webcal://api.example.com/api/v1/calendar/tok-one.ics');
    expect(screen.getByText(/No calendar has read it yet/)).toBeInTheDocument();
    expect(await axeViolations(container)).toEqual([]);

    userEvent.click(screen.getByRole('button', { name: 'Copy' }));
    expect(writeText).toHaveBeenCalledWith(URL1);
    expect(await screen.findByRole('button', { name: 'Copied' })).toBeInTheDocument();

    userEvent.click(screen.getByRole('button', { name: 'New link' }));
    await confirmDialog('New link');
    await waitFor(() => expect(screen.getByLabelText('Your private calendar link')).toHaveValue(URL2));

    userEvent.click(screen.getByRole('button', { name: 'Turn off' }));
    await confirmDialog('Turn off');
    expect(await screen.findByRole('button', { name: 'Get calendar link' })).toBeInTheDocument();
    expect(screen.queryByLabelText('Your private calendar link')).not.toBeInTheDocument();
    expect(api.revokeCalendarFeedAPICall).toHaveBeenCalledWith('u1', 'tok');
  });

  test('an existing link is shown on open; a failure shows an error', async () => {
    api.getCalendarFeedAPICall.mockResolvedValue({ ...on(URL1), last_fetched_at: '2026-12-04T08:00:00Z' });
    api.revokeCalendarFeedAPICall.mockRejectedValue({ status: 0, message: 'offline' });
    render(<CalendarFeed />, FEEDBACK);
    expect(await screen.findByLabelText('Your private calendar link')).toHaveValue(URL1);
    expect(screen.getByText(/Last read by a calendar/)).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Turn off' }));
    await confirmDialog('Turn off');
    expect(await screen.findByText(/offline|couldn't update the calendar link/)).toBeInTheDocument();      // the network error toast
    expect(screen.getByLabelText('Your private calendar link')).toHaveValue(URL1);
  });

  test('webcalUrl', () => {
    expect(api.webcalUrl('http://localhost:5000/api/v1/calendar/x.ics')).toBe('webcal://localhost:5000/api/v1/calendar/x.ics');
  });
});
