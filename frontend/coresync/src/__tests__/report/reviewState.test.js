import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { reviewKey, shouldPromptReview } from '../../report/reviewState';
import TodayView from '../../canvas/TodayView';
import { useAuth } from '../../context/AuthContext';
import FeedbackProvider from '../../components/feedback/FeedbackProvider';
import { jsonResponse, PROFILE, VALUE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../context/NotificationsContext', () => ({ useNotifications: () => ({ subscribe: () => () => {} }) }));

const SUNDAY = new Date(2026, 11, 6, 10);      // Sun 6 Dec 2026
const MONDAY = new Date(2026, 11, 7, 10);

afterEach(() => { localStorage.clear(); vi.useRealTimers(); });

describe('weekly review entry point (I-02.22)', () => {
  test('Sundays only, until this week\'s review is finished', () => {
    expect(shouldPromptReview('u1', SUNDAY)).toBe(true);
    expect(shouldPromptReview('u1', MONDAY)).toBe(false);
    expect(shouldPromptReview(undefined, SUNDAY)).toBe(false);
    localStorage.setItem(reviewKey('u1', SUNDAY), JSON.stringify({ step: 1, finished: false }));
    expect(shouldPromptReview('u1', SUNDAY)).toBe(true);
    localStorage.setItem(reviewKey('u1', SUNDAY), JSON.stringify({ step: 2, finished: true }));
    expect(shouldPromptReview('u1', SUNDAY)).toBe(false);
  });

  test('the week runs Monday to Sunday', () => {
    expect(reviewKey('u1', SUNDAY)).toBe('coresync.review.u1.2026-11-30');
    expect(reviewKey('u1', MONDAY)).toBe('coresync.review.u1.2026-12-07');
  });

  test('Today links to /app/review on a Sunday', async () => {
    vi.useFakeTimers({ toFake: ['Date'] });
    vi.setSystemTime(SUNDAY);
    useAuth.mockReturnValue({ profile: PROFILE });
    fetch.mockImplementation(() => jsonResponse([]));
    render(<MemoryRouter><FeedbackProvider><TodayView values={[VALUE]} goals={[]} onAddValue={vi.fn()} /></FeedbackProvider></MemoryRouter>);
    const link = await screen.findByRole('link', { name: 'Start the weekly review' });
    expect(link).toHaveAttribute('href', '/app/review');
    expect(screen.getByRole('complementary', { name: 'Weekly review' })).toBeInTheDocument();
  });
});
