import { useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

/**
 * Email links ask people to log in with `/?login=1` (e.g. the inactive-account warning, B-015). Once the session
 * restore is done: signed in → `/app`; otherwise the landing page with the login dialog open (the same
 * `state.login` the route guard uses). The parameter is dropped from the address either way.
 */
export default function LoginLink() {
  const { profile, initializing } = useAuth();
  const { search } = useLocation();
  const navigate = useNavigate();
  const requested = new URLSearchParams(search).get('login') === '1';

  useEffect(() => {
    if (!requested || initializing) return;
    if (profile) navigate('/app', { replace: true });
    else navigate('/', { replace: true, state: { login: true } });
  }, [requested, initializing, profile, navigate]);

  return null;
}
