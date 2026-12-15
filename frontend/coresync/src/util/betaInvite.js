import { useEffect, useState } from 'react';
import { getSignupOptionsAPICall } from './api/user.api';

/**
 * BR-19: invite-only sign-up during the private beta. `GET /signup/options` says whether a code is needed (fetched
 * once per page load). A shared link `https://…/?invite=CODE` opens Sign up with the code filled in; the code is kept
 * in sessionStorage so it survives moving around the site before signing up.
 */
const KEY = 'cs.inviteCode';
let options = null;

export function loadInviteRequired() {
  if (!options) {
    options = getSignupOptionsAPICall()
      .then((body) => body?.invite_required === true)
      .catch(() => { options = null; return false; });
  }
  return options;
}

/** For tests: forget the cached answer. */
export function resetInviteRequired() { options = null; }

export function useInviteRequired() {
  const [required, setRequired] = useState(false);
  useEffect(() => {
    let live = true;
    loadInviteRequired().then((value) => { if (live) setRequired(value); });
    return () => { live = false; };
  }, []);
  return required;
}

/** The code from `?invite=` (remembered for the visit), or the one remembered earlier, or ''. */
export function inviteFromLink() {
  let code = '';
  try { code = new URLSearchParams(window.location.search).get('invite') || ''; } catch { /* no URL */ }
  code = code.trim().slice(0, 40);
  try {
    if (code) window.sessionStorage.setItem(KEY, code);
    else code = window.sessionStorage.getItem(KEY) || '';
  } catch { /* storage blocked */ }
  return code;
}

/** Whether this page was opened from an invite link (opens Sign up once). */
export function openedFromInviteLink() {
  try { return Boolean(new URLSearchParams(window.location.search).get('invite')); } catch { return false; }
}
