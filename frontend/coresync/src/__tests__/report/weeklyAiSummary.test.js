import { render, screen, waitFor } from '@testing-library/react';
import WeeklyAiSummary from '../../report/WeeklyAiSummary';
import { linkFor, notificationText } from '../../components/InboxPopover';
import { useAuth } from '../../context/AuthContext';
import i18n from '../../i18n';
import { jsonResponse, PROFILE } from '../../test-utils';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const SUMMARY = {
  report_id: 'r1', week: '2026-12-06', kind: 'draft', label: 'ai_suggestion',
  output: { went_well: 'You kept up “Call mom”: 6 of 7 days.', slipped: 'Evening run slipped: 6 of 7 missed.',
    suggestion: 'Try moving “Evening run” to a time that fits better.', value_ids: ['v1'] },
};

describe('Weekly AI recap on the report (I-16.09)', () => {
  test('opted-in users see what went well, what slipped and one suggestion, labelled as AI', async () => {
    useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true } });
    fetch.mockReturnValue(jsonResponse({ summary: SUMMARY }));
    render(<WeeklyAiSummary />);
    expect(await screen.findByRole('heading', { name: 'Your week' })).toBeInTheDocument();
    expect(screen.getByText(/6 of 7 days/)).toBeInTheDocument();
    expect(screen.getByText(/Evening run slipped/)).toBeInTheDocument();
    expect(screen.getByText(/Try moving/)).toBeInTheDocument();
    expect(screen.getByText('AI suggestion')).toBeInTheDocument();
    expect(fetch.mock.calls[0][0]).toBe('http://api.test/api/v1/users/u1/ai/weekly-summary');
  });

  test('nothing without opt-in (no request) or without a recap', async () => {
    useAuth.mockReturnValue({ profile: PROFILE });
    const { container, unmount } = render(<WeeklyAiSummary />);
    expect(container).toBeEmptyDOMElement();
    expect(fetch).not.toHaveBeenCalled();
    unmount();
    useAuth.mockReturnValue({ profile: { ...PROFILE, ai_opt_in: true } });
    fetch.mockReturnValue(jsonResponse({ summary: null }));
    const second = render(<WeeklyAiSummary />);
    await waitFor(() => expect(fetch).toHaveBeenCalled());
    expect(second.container).toBeEmptyDOMElement();
  });

  test('the inbox line leads to the saved report it belongs to (RP-01), else to the report', () => {
    const item = { type: 'insight.new', i18n: { code: 'AI_WEEKLY_SUMMARY', params: {} }, data: { report_id: 'r1' } };
    expect(linkFor(item)).toBe('/app/report/r1');
    expect(linkFor({ ...item, data: {} })).toBe('/app/report');
    expect(notificationText(i18n.t.bind(i18n), item)).toBe('Your AI weekly recap is ready');
  });
});
