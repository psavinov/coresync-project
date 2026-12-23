import { useState } from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import PauseEverything, { PausedBanner } from '../../canvas/PauseEverything';
import { CanvasProvider, useCanvas } from '../../context/CanvasContext';
import { useAuth } from '../../context/AuthContext';
import { ACTION, jsonResponse, PROFILE } from '../../test-utils';
import { FEEDBACK } from '../../test-utils/feedback';
import { axeViolations } from '../../test-utils/axe';
import { openPause } from '../../util/dates';

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));

const PAUSED = { ...ACTION, repeat: true, repeat_rule: 'daily', pauses: [{ from: '2024-05-10', source: 'account' }] };
const sent = () => fetch.mock.calls.filter(([, init]) => init?.method === 'POST')
  .map(([url, init]) => [url.replace('http://api.test/api/v1', ''), init.body && JSON.parse(init.body)]);

function Page() {
  const [profile, setProfile] = useState(PROFILE);
  useAuth.mockReturnValue({ profile, setProfile });
  return <CanvasProvider><PausedBanner /><PauseEverything /><Loaded /></CanvasProvider>;
}
const Loaded = () => <output>{useCanvas().actions.length}</output>;

test('openPause: running or ahead, never one that is over', () => {
  const today = new Date(2024, 4, 10);
  expect(openPause([{ from: '2024-05-01', until: '2024-05-10' }], today)).toBeNull();   // until is due again
  expect(openPause([{ from: '2024-05-01', until: '2024-05-11' }], today)).toBeTruthy();
  expect(openPause([null, { from: '2024-05-12' }], today)).toBeTruthy();
  expect(openPause(undefined, today)).toBeNull();
});

test('pause everything, the banner says so, Resume ends it (I-04.30)', async () => {
  fetch.mockImplementation((url) => jsonResponse(url.endsWith('/pause') ? { paused: { from: '2024-05-10' } }
    : url.endsWith('/resume') ? { paused: null } : [PAUSED]));
  const { container } = render(<Page />, FEEDBACK);
  expect(screen.queryByRole('status', { name: '' })?.textContent || '').not.toMatch(/Everything is paused/);
  userEvent.click(screen.getByRole('button', { name: 'Pause' }));
  expect(await screen.findAllByText('Everything is paused.')).not.toHaveLength(0);
  expect(sent()).toEqual([['/users/u1/pause', { until: null }]]);
  await waitFor(() => expect(container.querySelector('output')).toHaveTextContent('1'));   // the actions were reloaded
  expect(await axeViolations(container)).toEqual([]);
  userEvent.click(screen.getAllByRole('button', { name: 'Resume' })[0]);
  expect(await screen.findByText('Welcome back. Your actions are due again from today.')).toBeInTheDocument();
  expect(sent()[1][0]).toBe('/users/u1/resume');
  expect(screen.getByRole('button', { name: 'Pause' })).toBeInTheDocument();
});

test('a failure leaves it as it was', async () => {
  fetch.mockImplementation(() => jsonResponse({ code: 'SERVER_ERROR' }, { ok: false, status: 500 }));
  render(<Page />, FEEDBACK);
  userEvent.click(screen.getByRole('button', { name: 'Pause' }));
  await waitFor(() => expect(sent()).toHaveLength(1));
  await waitFor(() => expect(screen.getByRole('button', { name: 'Pause' })).toBeEnabled());
  expect(screen.queryByRole('button', { name: 'Resume' })).not.toBeInTheDocument();
});
