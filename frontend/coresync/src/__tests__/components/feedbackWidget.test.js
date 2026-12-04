import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import FeedbackDialog, { feedbackContext, MAX_SCREENSHOT_BYTES } from '../../components/support/FeedbackDialog';
import ProfileBar from '../../components/ProfileBar';
import { useAuth } from '../../context/AuthContext';
import { sendFeedbackAPICall } from '../../util/api/support.api';
import { FEEDBACK } from '../../test-utils/feedback';
import { axeViolations } from '../../test-utils/axe';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/support.api', () => ({ sendFeedbackAPICall: vi.fn() }));

const PROFILE = { _id: 'u1', name: 'Wendy', email: 'wendy@example.com', token: 'tok' };

beforeEach(() => {
  vi.clearAllMocks();
  useAuth.mockReturnValue({ profile: PROFILE, logout: vi.fn() });
  sendFeedbackAPICall.mockResolvedValue({ _id: 'k1', ref: 'TABC23', status: 'open' });
  window.history.pushState({}, '', '/app/report?token=secret#x');
  document.documentElement.lang = 'en';
  document.documentElement.setAttribute('data-bs-theme', 'dark');
});

describe('help menu (I-14.12)', () => {
  test('links the help center and opens the widget preset to each kind', () => {
    const onFeedback = vi.fn();
    render(<ProfileBar setOpenCanvas={vi.fn()} handleMenuClick={(fn) => fn()} setOpenSettings={vi.fn()}
      onFeedback={onFeedback} />, { wrapper: MemoryRouter });
    userEvent.click(screen.getByRole('button', { name: /Wendy/ }));
    expect(screen.getByText('Help center').closest('a')).toHaveAttribute('href', '/help');
    userEvent.click(screen.getByText('Report a bug'));
    expect(onFeedback).toHaveBeenCalledWith('bug');
    userEvent.click(screen.getByRole('button', { name: /Wendy/ }));
    userEvent.click(screen.getByText('Request a feature'));
    expect(onFeedback).toHaveBeenLastCalledWith('feature');
  });

  test('without a feedback handler only the help center is offered', () => {
    render(<ProfileBar setOpenCanvas={vi.fn()} handleMenuClick={(fn) => fn()} setOpenSettings={vi.fn()} />,
      { wrapper: MemoryRouter });
    userEvent.click(screen.getByRole('button', { name: /Wendy/ }));
    expect(screen.queryByText('Send feedback')).toBeNull();
  });
});

describe('feedback dialog (I-14.12)', () => {
  test('context: version, route without query or hash, locale, theme; no PII', () => {
    expect(feedbackContext()).toEqual({ route: '/app/report', locale: 'en', theme: 'dark' });
  });

  test('sends a bug report with its context and closes with a thank-you', async () => {
    const onClose = vi.fn();
    render(<FeedbackDialog initialType="bug" onClose={onClose} />, FEEDBACK);
    expect(screen.getByRole('dialog', { name: 'Report a bug' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'A bug' })).toBeChecked();
    expect(screen.getByText(/We reply to wendy@example.com/)).toBeInTheDocument();
    expect(await axeViolations(document.body)).toEqual([]);
    userEvent.type(screen.getByLabelText('What happened, and what did you expect?'), 'The chart is empty');
    userEvent.click(screen.getByRole('button', { name: 'Send' }));
    await waitFor(() => expect(onClose).toHaveBeenCalled());
    expect(sendFeedbackAPICall).toHaveBeenCalledWith({
      type: 'bug', body: 'The chart is empty', context: { route: '/app/report', locale: 'en', theme: 'dark' },
    }, 'tok');
    expect(await screen.findByText(/ticket TABC23/)).toBeInTheDocument();
  });

  test('an empty message is not sent; switching the kind changes the title', () => {
    render(<FeedbackDialog onClose={vi.fn()} />, FEEDBACK);
    userEvent.click(screen.getByRole('radio', { name: 'A feature idea' }));
    expect(screen.getByRole('dialog', { name: 'Request a feature' })).toBeInTheDocument();
    userEvent.click(screen.getByRole('button', { name: 'Send' }));
    expect(screen.getAllByText('Please tell us a bit more.').length).toBeGreaterThan(0);
    expect(sendFeedbackAPICall).not.toHaveBeenCalled();
  });

  test('attaches a screenshot as a data URL and refuses one that is too big', async () => {
    const onClose = vi.fn();
    render(<FeedbackDialog onClose={onClose} />, FEEDBACK);
    const input = screen.getByLabelText('Screenshot (optional)');
    userEvent.upload(input, new File([new Uint8Array(MAX_SCREENSHOT_BYTES + 1)], 'big.png', { type: 'image/png' }));
    expect(screen.getByText('The screenshot must be 2 MB or smaller.')).toBeInTheDocument();
    userEvent.upload(input, new File(['png-bytes'], 'shot.png', { type: 'image/png' }));
    userEvent.type(screen.getByLabelText('What would you like to tell us?'), 'Love it');
    userEvent.click(screen.getByRole('button', { name: 'Send' }));
    await waitFor(() => expect(onClose).toHaveBeenCalled());
    expect(sendFeedbackAPICall.mock.calls[0][0].screenshot).toMatch(/^data:image\/png;base64,/);
  });

  test('a failed send keeps the dialog open and shows the error', async () => {
    sendFeedbackAPICall.mockRejectedValue(new Error('boom'));
    const onClose = vi.fn();
    render(<FeedbackDialog onClose={onClose} />, FEEDBACK);
    userEvent.type(screen.getByLabelText('What would you like to tell us?'), 'Hi');
    userEvent.click(screen.getByRole('button', { name: 'Send' }));
    expect(await screen.findByText('boom')).toBeInTheDocument();
    expect(onClose).not.toHaveBeenCalled();
  });
});
