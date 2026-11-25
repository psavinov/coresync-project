/**
 * Analytics event schema on the client (plans/11 I-14.01). The JSON is identical to
 * backend/src/analytics/events.json (checked by a backend test). Only `client` events
 * may be sent from the browser; values are ids, slugs, counts, booleans or enums.
 */
import schema from './events.json';

export const EVENTS = schema.events;
const ID = /^[A-Za-z0-9-]{1,64}$/;
const KEY = /^[a-z0-9][a-z0-9._-]{0,99}$/;
const MAX_COUNT = 1000000;

function valid(kind, value) {
  if (Array.isArray(kind)) return kind.includes(value);
  if (kind === 'bool') return typeof value === 'boolean';
  if (kind === 'count') return Number.isInteger(value) && value >= 0 && value <= MAX_COUNT;
  if (kind === 'id') return typeof value === 'string' && ID.test(value);
  if (kind === 'key') return typeof value === 'string' && KEY.test(value);
  throw new Error(`unknown property type ${kind}`);
}

/** Returns the props if `name` is a valid client event, else throws (so bugs show up in tests). */
export function validateClientEvent(name, props = {}) {
  const spec = EVENTS[name];
  if (!spec) throw new Error(`unknown event ${name}`);
  if (spec.source !== 'client') throw new Error(`${name} is a ${spec.source} event`);
  const unknown = Object.keys(props).filter((p) => !(p in spec.props));
  if (unknown.length) throw new Error(`${name}: unknown properties ${unknown.join(', ')}`);
  Object.entries(props).forEach(([prop, value]) => {
    if (!valid(spec.props[prop], value)) throw new Error(`${name}.${prop}: invalid value`);
  });
  return { ...props };
}
