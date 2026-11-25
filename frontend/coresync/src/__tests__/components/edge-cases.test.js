import { act, fireEvent, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Main from '../../components/Main';
import Signup from '../../components/Signup';
import Settings from '../../components/Settings';
import CanvasToolbar from '../../canvas/CanvasToolbar';
import { useAuth } from '../../context/AuthContext';
import * as valueApi from '../../util/api/value.api';
import { GOAL, PROFILE, VALUE } from '../../test-utils';
import * as googleOAuth from '@react-oauth/google'; // mocked in setupTests.js

vi.mock('../../context/AuthContext', () => ({ useAuth: vi.fn() }));
vi.mock('../../util/api/value.api');

let auth;
beforeEach(() => {
  auth = { profile: null, login: vi.fn(), signup: vi.fn(), loginWithGoogle: vi.fn(), setProfile: vi.fn(), updateProfile: vi.fn() };
  useAuth.mockImplementation(() => auth);
  valueApi.getDefaultValuesAPICall.mockImplementation((ok) => ok([]));
});

test('Main: login modal can switch back to signup and close', () => {
  render(<Main setOpenCanvas={vi.fn()} />);
  userEvent.click(screen.getByText('Get Started'));
  userEvent.click(screen.getByText('Login'));
  userEvent.click(screen.getByText('Sign Up'));
  expect(screen.getByText('CORESYNC Signup')).toBeInTheDocument();
  userEvent.click(screen.getByText('Close'));
  expect(screen.queryByText('CORESYNC Signup')).toBeNull();
});

describe('Signup edge cases', () => {
  const google = () => googleOAuth.__googleLoginTrigger;

  test('Google popup failure resets the switch', () => {
    render(<Signup setOpenSignup={vi.fn()} signup={vi.fn()} />);
    userEvent.click(screen.getByLabelText('Use Google account to signup'));
    act(() => google().options.onError());
    expect(screen.getByText('Unable to signup with Google, please try again later.')).toBeInTheDocument();
    expect(screen.getByLabelText('Use Google account to signup')).not.toBeChecked();
  });

  test('Google userinfo failure resets the switch', async () => {
    fetch.mockRejectedValue(new Error('offline'));
    render(<Signup setOpenSignup={vi.fn()} signup={vi.fn()} />);
    userEvent.click(screen.getByLabelText('Use Google account to signup'));
    await act(async () => { google().options.onSuccess({ access_token: 'x' }); await Promise.resolve(); await Promise.resolve(); });
    expect(screen.getByText('Unable to signup with Google, please try again later.')).toBeInTheDocument();
  });

  test('date of birth can be picked and is sent', () => {
    const signup = vi.fn();
    render(<Signup setOpenSignup={vi.fn()} signup={signup} />);
    userEvent.click(screen.getByLabelText('Date of birth'));
    fireEvent.click(screen.getAllByText('15').pop());
    userEvent.type(screen.getByLabelText('Name'), 'Ada');
    userEvent.type(screen.getByLabelText('Email'), 'ada@example.com');
    userEvent.type(screen.getByLabelText('Password'), 'password1');
    userEvent.type(screen.getByLabelText('Confirm password'), 'password1');
    userEvent.click(screen.getByLabelText('I agree to the Terms of service and Privacy policy'));
    userEvent.click(screen.getByText('I am not a robot'));
    userEvent.click(screen.getByRole('button', { name: 'Signup' }));
    expect(signup.mock.calls[0][0].date_of_birth).toMatch(/-15T00:00:00$/);
  });

  test('close', () => {
    const setOpenSignup = vi.fn();
    render(<Signup setOpenSignup={setOpenSignup} signup={vi.fn()} />);
    userEvent.click(screen.getByText('Close'));
    expect(setOpenSignup).toHaveBeenCalledWith(false);
  });
});

describe('Settings edge cases', () => {
  beforeEach(() => { auth.profile = PROFILE; });

  test('edits email, location and date of birth', () => {
    render(<Settings setOpenSettings={vi.fn()} />);
    userEvent.clear(screen.getByLabelText('Email address'));
    userEvent.type(screen.getByLabelText('Email address'), 'new@example.com');
    userEvent.click(screen.getByLabelText('Date of birth'));
    fireEvent.click(screen.getAllByText('20').pop());
    userEvent.click(screen.getByText('Social'));
    userEvent.type(screen.getByLabelText("User's location"), 'Lisbon');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    const payload = auth.updateProfile.mock.calls[0][2];
    expect(payload.email).toBe('new@example.com');
    expect(payload.location).toBe('Lisbon');
    expect(payload.date_of_birth).toBe('1990-01-20T00:00:00');
  });

  test('reverse geocoding HTTP error is reported', async () => {
    navigator.geolocation = { getCurrentPosition: (ok) => ok({ coords: { latitude: 1, longitude: 2 } }) };
    fetch.mockResolvedValue({ ok: false });
    render(<Settings setOpenSettings={vi.fn()} />);
    userEvent.click(screen.getByText('Social'));
    await act(async () => { userEvent.click(document.querySelector('.cs-icon-location').closest('button')); });
    expect(await screen.findByText('Error retrieving address')).toBeInTheDocument();
  });

  test('alerts can be dismissed', () => {
    auth.updateProfile.mockImplementation((id, t, u, ok) => ok(u));
    render(<Settings setOpenSettings={vi.fn()} />);
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    userEvent.click(document.querySelector('.alert .btn-close'));
    expect(screen.queryByText('Profile updated successfully.')).toBeNull();
  });
});

describe('CanvasToolbar edge cases', () => {
  const props = (overrides = {}) => ({
    selectedValue: VALUE, selectedGoal: null, setOpenGoals: vi.fn(), openGoals: true,
    setSelectedValue: vi.fn(), setSelectedGoal: vi.fn(), values: [], addValue: vi.fn(),
    goals: [GOAL], addGoal: vi.fn(), updateGoal: vi.fn(), ...overrides,
  });

  beforeEach(() => { auth.profile = PROFILE; });

  test('"Add goal" creates a root goal for the selected value', () => {
    const p = props();
    render(<CanvasToolbar {...p} />);
    userEvent.click(screen.getByText('Actions...'));
    userEvent.click(screen.getByText('Add goal'));
    userEvent.type(screen.getByPlaceholderText('Enter your goal here...'), 'Root');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(p.addGoal.mock.calls[0][1]).toEqual(expect.objectContaining({ title: 'Root', value_id: 'v1' }));
    expect(p.addGoal.mock.calls[0][1]).not.toHaveProperty('parent_goal_id');
  });

  test('a newly created value becomes selected and goals close', () => {
    const p = props({ openGoals: false });
    p.addValue.mockImplementation((u, d, t, ok) => ok({ ...VALUE, _id: 'new' }));
    render(<CanvasToolbar {...p} />);
    userEvent.click(screen.getByText('Actions...'));
    userEvent.click(screen.getByText('Add value'));
    userEvent.click(screen.getByText('Add your own'));
    userEvent.type(screen.getByPlaceholderText('Enter your custom value title...'), 'New one');
    userEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(p.setSelectedValue).toHaveBeenCalledWith(expect.objectContaining({ _id: 'new' }));
    expect(p.setOpenGoals).toHaveBeenCalledWith(false);
  });
});
