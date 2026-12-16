/**
 * Score breakdown helpers (RP-02). The backend sends unrounded points per value (`points_lost`, and per-value point
 * deltas between two reports); rounding happens here only, so what's shown always adds up to the number it explains.
 */

/**
 * Whole numbers that add up to `total`: floor each part, then hand the rest out by largest remainder (or take it
 * back from the smallest remainders when the parts overshoot). Works for negative parts too.
 */
export function largestRemainder(parts, total) {
  const floors = parts.map((part) => Math.floor(part));
  let rest = total - floors.reduce((sum, n) => sum + n, 0);
  const order = parts.map((part, i) => ({ i, frac: part - floors[i] }));
  order.sort((a, b) => (rest > 0 ? b.frac - a.frac : a.frac - b.frac) || a.i - b.i);
  const out = [...floors];
  for (let k = 0; rest !== 0 && order.length; k = (k + 1) % order.length) {
    out[order[k].i] += rest > 0 ? 1 : -1;
    rest += rest > 0 ? -1 : 1;
  }
  return out;
}

/**
 * "Where the points go": each value's rounded cost, adding up to 100 − score. Values on track (aligned) are summed
 * into `onTrack` rather than listed as costs. Rows are largest first; `byId` has every value's rounded points.
 */
export function pointsBreakdown(byValue = {}, values = [], score = null) {
  if (typeof score !== 'number') return null;
  const ids = Object.keys(byValue || {}).filter((id) => typeof byValue[id]?.points_lost === 'number');
  if (!ids.length) return null;
  const rounded = largestRemainder(ids.map((id) => byValue[id].points_lost), 100 - score);
  const byId = Object.fromEntries(ids.map((id, i) => [id, rounded[i]]));
  const value = (id) => values.find((v) => v._id === id);
  const rows = ids
    .filter((id) => byValue[id].status !== 'aligned' && byId[id] > 0)
    .map((id) => ({ id, title: value(id)?.title || '', points: byId[id], direction: byValue[id].direction || 'under',
      color: value(id)?.color }))
    .sort((a, b) => b.points - a.points || a.title.localeCompare(b.title));
  const onTrack = ids.filter((id) => byValue[id].status === 'aligned').reduce((sum, id) => sum + byId[id], 0);
  return { score, lost: 100 - score, rows, onTrack, byId };
}

/**
 * "What moved the score" between two reports: one step per value, rounded so the steps add up to the change shown
 * (`to − from`). A value that costs fewer points raised the score. Steps of 0 are left out; largest effect first.
 */
export function scoreMoves(byValue = {}, alignment = {}) {
  const { from, to } = alignment || {};
  if (typeof from !== 'number' || typeof to !== 'number') return null;
  const ids = Object.keys(byValue || {}).filter((id) => typeof byValue[id]?.points?.delta === 'number');
  if (!ids.length) return null;                        // a response without points (older API): show nothing
  const effects = largestRemainder(ids.map((id) => -byValue[id].points.delta), to - from);
  const steps = ids.map((id, i) => ({ id, ...byValue[id], effect: effects[i] }))
    .filter((step) => step.effect !== 0)
    .sort((a, b) => Math.abs(b.effect) - Math.abs(a.effect) || String(a.title).localeCompare(String(b.title)));
  return { from, to, steps };
}

/** "+9" / "−3" with a real minus sign. */
export const signed = (n) => (n > 0 ? `+${n}` : n < 0 ? `−${Math.abs(n)}` : '0');
