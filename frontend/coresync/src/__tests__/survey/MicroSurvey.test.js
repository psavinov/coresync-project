import { render, screen, fireEvent, act } from '@testing-library/react';
import MicroSurvey from '../../components/survey/MicroSurvey';
import { useAuth } from '../../context/AuthContext';
import * as api from '../../util/api/survey.api';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/survey.api');

beforeEach(() => {
  vi.resetAllMocks();
  useAuth.mockReturnValue({ profile: { _id: 'u1', token: 't' } });
  api.postSurveyAPICall.mockImplementation((u, body, t, ok) => ok({ ok: true }));
});

function due(survey, trigger) {
  api.getSurveyAPICall.mockImplementation((u, context, t, ok) => ok({ survey, trigger }));
}

it('shows NPS 0–10 when due, takes the slot, and records one tap as the answer', () => {
  vi.useFakeTimers();
  due('nps', 'tenure');
  render(<MicroSurvey context="app" />);
  expect(api.getSurveyAPICall.mock.calls[0][1]).toBe('app');
  expect(api.postSurveyAPICall.mock.calls[0][1]).toEqual({ survey: 'nps', trigger: 'tenure', action: 'shown' });
  expect(screen.getAllByRole('button', { name: /out of 10/ })).toHaveLength(11);
  fireEvent.click(screen.getByRole('button', { name: '9 out of 10' }));
  expect(api.postSurveyAPICall.mock.calls[1][1]).toEqual({ survey: 'nps', trigger: 'tenure', action: 'answered', score: 9 });
  expect(screen.getByRole('status')).toHaveTextContent('Thank you');
  act(() => { vi.advanceTimersByTime(5000); });
  expect(screen.queryByRole('status')).toBeNull();
  vi.useRealTimers();
});

it('offers CSAT 1–5 after a review and can be dismissed', () => {
  due('csat', 'weekly_review');
  render(<MicroSurvey context="weekly_review" />);
  expect(screen.getAllByRole('button', { name: /out of 5/ }).map((b) => b.textContent)).toEqual(['1', '2', '3', '4', '5']);
  fireEvent.click(screen.getByRole('button', { name: 'Not now' }));
  expect(api.postSurveyAPICall.mock.calls[1][1]).toEqual({ survey: 'csat', trigger: 'weekly_review', action: 'dismissed' });
  expect(screen.queryByRole('group')).toBeNull();
});

it('stays hidden when nothing is due or another tab took the slot', () => {
  due(null, null);
  const { container, unmount } = render(<MicroSurvey context="app" />);
  expect(container).toBeEmptyDOMElement();
  expect(api.postSurveyAPICall).not.toHaveBeenCalled();
  unmount();
  due('nps', 'tenure');
  api.postSurveyAPICall.mockImplementation((u, body, t, ok, fail) => fail({ status: 409 }));
  const second = render(<MicroSurvey context="app" />);
  expect(second.container).toBeEmptyDOMElement();
});
