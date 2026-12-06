import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import AiResult from '../../components/ai/AiResult';
import * as analytics from '../../analytics/client';

vi.mock('../../analytics/client', async (importOriginal) => ({ ...(await importOriginal()), trackEvent: vi.fn() }));

describe('thumbs on AI drafts (I-16.11)', () => {
  test('one rated event per choice, with the use case and no text', () => {
    render(<AiResult result={{ kind: 'draft', use_case: 'report_explanation', output: {} }}><p>Draft</p></AiResult>);
    const up = screen.getByRole('button', { name: 'Helpful' });
    userEvent.click(up);
    userEvent.click(up);                                                     // same choice again: nothing new
    expect(up).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('status')).toHaveTextContent('Thanks for the feedback.');
    userEvent.click(screen.getByRole('button', { name: 'Not helpful' }));
    expect(analytics.trackEvent.mock.calls).toEqual([
      ['ai_draft_rated', { use_case: 'report_explanation', rating: 'up' }],
      ['ai_draft_rated', { use_case: 'report_explanation', rating: 'down' }],
    ]);
  });

  test('no thumbs for safety answers or results without a known use case', () => {
    const { rerender } = render(<AiResult result={{ kind: 'resources', use_case: 'goal_sharpening', output: { message: 'm' } }} />);
    expect(screen.queryByRole('button', { name: 'Helpful' })).not.toBeInTheDocument();
    rerender(<AiResult result={{ kind: 'draft', output: {} }}><p>x</p></AiResult>);
    expect(screen.queryByRole('button', { name: 'Helpful' })).not.toBeInTheDocument();
  });
});
