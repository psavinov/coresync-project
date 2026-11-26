import { act, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import FeedbackProvider, { errorDetails, TOAST_DURATION, UNDO_DURATION, useConfirm, useToast } from '../../components/feedback/FeedbackProvider';
import { ApiError } from '../../util/api/client';

function Harness({ onReady }) {
  const toast = useToast();
  const confirm = useConfirm();
  onReady({ toast, confirm });
  return <button type="button">Trigger</button>;
}

function setup() {
  const api = {};
  render(<FeedbackProvider><Harness onReady={(value) => Object.assign(api, value)} /></FeedbackProvider>);
  return api;
}

const region = () => screen.getByRole('region', { name: 'Messages' });
const liveRegion = (mode) => region().querySelector(`[aria-live="${mode}"]`);

describe('toasts (I-04.04)', () => {
  afterEach(() => vi.useRealTimers());

  test('live regions exist before any toast; errors go to the assertive one, others to the polite one', () => {
    const { toast } = setup();
    expect(liveRegion('assertive')).toBeEmptyDOMElement();
    expect(liveRegion('polite')).toBeEmptyDOMElement();
    act(() => { toast.success('Saved'); toast.error(new Error('Broken')); });
    expect(within(liveRegion('polite')).getByText('Saved')).toBeInTheDocument();
    expect(within(liveRegion('assertive')).getByText('Broken')).toBeInTheDocument();
  });

  test('errors show the request id (without repeating it in the message) and stay until dismissed', () => {
    vi.useFakeTimers();
    const { toast } = setup();
    const error = new ApiError('Server error (Error ID: req-42)', { status: 500, requestId: 'req-42' });
    act(() => { toast.error(error); });
    expect(screen.getByText('Server error')).toBeInTheDocument();
    expect(screen.getByText('req-42').tagName).toBe('CODE');
    act(() => { vi.advanceTimersByTime(60_000); });
    expect(screen.getByText('Server error')).toBeInTheDocument();
    act(() => { screen.getByRole('button', { name: 'Dismiss' }).click(); });
    expect(screen.queryByText('Server error')).toBeNull();
  });

  test('success toasts hide on their own, but not while hovered', () => {
    vi.useFakeTimers();
    const { toast } = setup();
    act(() => { toast.success('Saved'); });
    const card = screen.getByText('Saved').closest('[data-variant]');
    act(() => { userEvent.hover(card); vi.advanceTimersByTime(TOAST_DURATION.success + 1000); });
    expect(screen.getByText('Saved')).toBeInTheDocument();
    act(() => { userEvent.unhover(card); vi.advanceTimersByTime(TOAST_DURATION.success); });
    expect(screen.queryByText('Saved')).toBeNull();
  });

  test('undoable toasts offer Undo for 10 s (I-04.06)', () => {
    vi.useFakeTimers();
    const { toast } = setup();
    const undo = vi.fn();
    act(() => { toast.undoable('Deleted it.', undo); });
    expect(UNDO_DURATION).toBe(10000);
    act(() => { vi.advanceTimersByTime(9000); });
    expect(screen.getByRole('button', { name: 'Undo' })).toBeInTheDocument();
    act(() => { vi.advanceTimersByTime(1500); });
    expect(screen.queryByText('Deleted it.')).toBeNull();
    act(() => { toast.undoable('No undo here.'); });
    expect(screen.queryByRole('button', { name: 'Undo' })).toBeNull();
  });

  test('an action button runs and closes the toast', () => {
    const { toast } = setup();
    const undo = vi.fn();
    act(() => { toast.info('Value archived', { action: { label: 'Undo', onClick: undo } }); });
    userEvent.click(screen.getByRole('button', { name: 'Undo' }));
    expect(undo).toHaveBeenCalled();
    expect(screen.queryByText('Value archived')).toBeNull();
  });

  test('errorDetails: message, fallback, request id', () => {
    expect(errorDetails(null, 'Fallback')).toEqual({ message: 'Fallback', requestId: null });
    expect(errorDetails('Plain')).toEqual({ message: 'Plain', requestId: null });
    expect(errorDetails({ message: 'Oops (Error ID: r1)', requestId: 'r1' })).toEqual({ message: 'Oops', requestId: 'r1' });
  });
});

describe('useConfirm (I-04.04)', () => {
  test('resolves true on confirm; focus starts on Cancel and returns to the trigger', async () => {
    const { confirm } = setup();
    const trigger = screen.getByRole('button', { name: 'Trigger' });
    trigger.focus();
    let answer;
    act(() => { confirm({ title: 'Delete it?', message: 'Gone for good.', confirmLabel: 'Delete', danger: true }).then((a) => { answer = a; }); });
    const dialog = await screen.findByRole('dialog', { name: 'Delete it?' });
    expect(dialog).toHaveAttribute('aria-describedby', 'confirm-message');
    await waitFor(() => expect(within(dialog).getByRole('button', { name: 'Cancel' })).toHaveFocus());
    expect(within(dialog).getByRole('button', { name: 'Delete' })).toHaveClass('btn-danger');
    userEvent.click(within(dialog).getByRole('button', { name: 'Delete' }));
    await waitFor(() => expect(answer).toBe(true));
    await waitFor(() => expect(screen.queryByRole('dialog')).toBeNull());
    await waitFor(() => expect(trigger).toHaveFocus());
  });

  test('Escape and the close button resolve false', async () => {
    const { confirm } = setup();
    let first;
    act(() => { confirm({ title: 'Sure?' }).then((a) => { first = a; }); });
    await screen.findByRole('dialog', { name: 'Sure?' });
    userEvent.keyboard('{Escape}');
    await waitFor(() => expect(first).toBe(false));

    let second;
    act(() => { confirm({ title: 'Again?' }).then((a) => { second = a; }); });
    userEvent.click(await screen.findByRole('button', { name: 'Close' }));
    await waitFor(() => expect(second).toBe(false));
  });

  test('a new question cancels the open one', async () => {
    const { confirm } = setup();
    let first;
    act(() => { confirm({ title: 'First?' }).then((a) => { first = a; }); });
    act(() => { confirm({ title: 'Second?' }); });
    await waitFor(() => expect(first).toBe(false));
    expect(await screen.findByRole('dialog', { name: 'Second?' })).toBeInTheDocument();
  });

  test('without the provider the hooks fail loudly when called, not when rendered', () => {
    let api;
    render(<Harness onReady={(value) => { api = value; }} />);
    expect(() => api.confirm({ title: 'x' })).toThrow('useConfirm() needs <FeedbackProvider>');
    expect(() => api.toast.error('x')).toThrow('useToast() needs <FeedbackProvider>');
  });
});
