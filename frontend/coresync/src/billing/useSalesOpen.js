import { useEffect, useState } from 'react';
import { getPlansAPICall } from '../util/api/billing.api';

/**
 * Whether paid plans can be bought right now (BILLING_ENABLED on the API, Stripe configured and synced): `available`
 * from the public `GET /billing/plans`, fetched once per page load. False while unknown or on an error, so during the
 * beta no upgrade button ever flashes up; the plans and prices still show, marked "Coming soon!".
 */
let status = null;

export function loadSalesOpen() {
  if (!status) {
    status = getPlansAPICall().then((body) => body?.available === true).catch(() => { status = null; return false; });
  }
  return status;
}

/** For tests: forget the cached answer. */
export function resetSalesOpen() { status = null; }

export function useSalesOpen() {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    let live = true;
    loadSalesOpen().then((value) => { if (live) setOpen(value); });
    return () => { live = false; };
  }, []);
  return open;
}
