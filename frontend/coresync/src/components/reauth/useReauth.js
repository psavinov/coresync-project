import { useCallback, useRef, useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import ReauthDialog from './ReauthDialog';

/**
 * Run a sensitive API call; when the server answers 401 REAUTH_REQUIRED (I-13.06), ask the user to confirm it's
 * them and retry with the fresh token.
 *
 *   const { guarded, reauthDialog } = useReauth();
 *   guarded((token, ok, fail) => deleteAccountAPICall(id, token, body, ok, fail), onSuccess, onError);
 *   return <>{…}{reauthDialog}</>;
 *
 * Cancelling calls `onError` with `{ code: 'REAUTH_CANCELLED' }`.
 */
export default function useReauth() {
  const { profile, setProfile } = useAuth();
  const tokenRef = useRef(profile?.token);
  tokenRef.current = profile?.token;
  const [pending, setPending] = useState(null);

  const guarded = useCallback((call, onSuccess, onError) => {
    call(tokenRef.current, onSuccess, (error) => {
      if (error?.code === 'REAUTH_REQUIRED') setPending({ call, onSuccess, onError });
      else if (onError) onError(error);
    });
  }, []);

  const reauthDialog = pending ? (
    <ReauthDialog
      onDone={(session) => {
        setProfile(session);
        setPending(null);
        pending.call(session.token, pending.onSuccess, pending.onError);
      }}
      onCancel={() => {
        setPending(null);
        if (pending.onError) pending.onError({ code: 'REAUTH_CANCELLED', message: '' });
      }}
    />
  ) : null;

  return { guarded, reauthDialog };
}
