import React, { useCallback, useEffect, useState } from 'react';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import ListGroup from 'react-bootstrap/ListGroup';
import { useAuth } from '../context/AuthContext';
import PasswordStrengthMeter from './common/PasswordStrengthMeter';
import { changePasswordAPICall, getSessionsAPICall, revokeSessionAPICall } from '../util/api/user.api';
import { formatIsoDay } from '../util/dates';

/** Settings › Security: change password (I-05.07) and active sessions (I-05.08). */
export function ChangePasswordForm() {
  const { profile, setProfile } = useAuth();
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [state, setState] = useState({ status: 'idle', message: '' });

  const submit = (event) => {
    event?.preventDefault();
    if (next !== confirm) { setState({ status: 'error', message: 'Passwords do not match.' }); return; }
    setState({ status: 'saving', message: '' });
    changePasswordAPICall(profile._id, profile.token, current, next,
      (data) => {
        setProfile(data);
        setCurrent(''); setNext(''); setConfirm('');
        setState({ status: 'done', message: 'Password changed. You were logged out on your other devices.' });
      },
      (error) => setState({ status: 'error', message: error?.message || 'Please try again later.' }));
  };

  return (
    <form onSubmit={submit} noValidate aria-labelledby="change-password-title">
      <h3 id="change-password-title" className="h6 mt-2">Change password</h3>
      {state.status === 'done' && <Alert variant="success" role="status">{state.message}</Alert>}
      {state.status === 'error' && <Alert variant="danger" role="alert">{state.message}</Alert>}
      <label htmlFor="current-password" className="form-label">Current password</label>
      <input id="current-password" type="password" autoComplete="current-password" className="form-control my-1"
        value={current} onChange={(e) => setCurrent(e.target.value)} />
      <label htmlFor="change-new-password" className="form-label mt-2">New password</label>
      <input id="change-new-password" type="password" autoComplete="new-password" className="form-control my-1"
        aria-describedby="password-strength" value={next} onChange={(e) => setNext(e.target.value)} />
      <PasswordStrengthMeter password={next} userInputs={[profile?.name, profile?.email]} />
      <label htmlFor="change-confirm-password" className="form-label">Confirm new password</label>
      <input id="change-confirm-password" type="password" autoComplete="new-password" className="form-control my-1"
        value={confirm} onChange={(e) => setConfirm(e.target.value)} />
      <div className="d-flex justify-content-end mt-2">
        <Button type="submit" size="sm" disabled={state.status === 'saving' || !current || !next}>
          {state.status === 'saving' ? 'Saving…' : 'Change password'}
        </Button>
      </div>
    </form>
  );
}

function describeAgent(userAgent) {
  if (!userAgent) return 'Unknown device';
  const browser = /Edg\//.test(userAgent) ? 'Edge' : /Firefox\//.test(userAgent) ? 'Firefox'
    : /Chrome\//.test(userAgent) ? 'Chrome' : /Safari\//.test(userAgent) ? 'Safari' : null;
  const os = /iPhone|iPad/.test(userAgent) ? 'iOS' : /Android/.test(userAgent) ? 'Android'
    : /Mac OS X|Macintosh/.test(userAgent) ? 'macOS' : /Windows/.test(userAgent) ? 'Windows' : /Linux/.test(userAgent) ? 'Linux' : null;
  return browser && os ? `${browser} on ${os}` : (browser || os || userAgent.slice(0, 40));
}

export function SessionsList() {
  const { profile, logout } = useAuth();
  const userId = profile?._id;
  const token = profile?.token;
  const [sessions, setSessions] = useState(null);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    if (!userId) return;
    getSessionsAPICall(userId, token, setSessions, (e) => setError(e?.message || 'Could not load sessions.'));
  }, [userId, token]);

  useEffect(() => { load(); }, [load]);

  const revoke = (session) => {
    revokeSessionAPICall(userId, token, session.id,
      (data) => { if (data?.current) logout(); else load(); },
      (e) => setError(e?.message || 'Could not log out that session.'));
  };

  return (
    <section aria-labelledby="sessions-title" className="mt-4">
      <h3 id="sessions-title" className="h6">Where you're logged in</h3>
      {error && <Alert variant="danger" role="alert">{error}</Alert>}
      {sessions === null && !error && <p>Loading…</p>}
      {sessions && (
        <ListGroup>
          {sessions.map((s) => (
            <ListGroup.Item key={s.id} className="d-flex justify-content-between align-items-center">
              <span>
                <strong>{describeAgent(s.user_agent)}</strong>
                {s.current && <span className="badge bg-success ms-2">This device</span>}
                <br />
                <small className="text-muted">Last active {formatIsoDay(s.last_used_at)}</small>
              </span>
              <Button size="sm" variant="outline-danger" onClick={() => revoke(s)}>
                Log out
              </Button>
            </ListGroup.Item>
          ))}
        </ListGroup>
      )}
    </section>
  );
}

export default function AccountSecurity() {
  return (
    <div>
      <ChangePasswordForm />
      <SessionsList />
    </div>
  );
}
