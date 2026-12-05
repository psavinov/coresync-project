// @ts-check
/**
 * Typed API calls (I-15.07): `apiCall(method, path, options)` checks the path, its parameters, the request body and
 * the response against `schema.d.ts`, which `make api-types` generates from the backend's OpenAPI spec
 * (openapi-typescript). Transport, auth, retries and errors stay in `request()` (client.js).
 *
 *   apiCall('patch', '/api/v1/users/{user_id}/values/{value_id}', { path: { user_id, value_id }, body: { title }, token })
 *
 * A module opts into checking with `// @ts-check` on its first line; `npm run typecheck` (tsc) runs on them.
 */
import { request } from './client';

/** @typedef {import('./schema').paths} Paths */
/** @typedef {import('./schema').components['schemas']} Schemas */
/** @typedef {'get' | 'post' | 'put' | 'patch' | 'delete'} Method */

/**
 * The operation for a path + method.
 * @template {keyof Paths} P
 * @template {Method} M
 * @typedef {M extends keyof Paths[P] ? Exclude<Paths[P][M], undefined | never> : never} Op
 */

/**
 * Path parameters of an operation (`{}` when it has none).
 * @template O
 * @typedef {O extends { parameters: { path: infer X } } ? ([X] extends [never] ? {} : X) : {}} PathParams
 */

/**
 * JSON request body of an operation (`never` when it takes none).
 * @template O
 * @typedef {O extends { requestBody: { content: { 'application/json': infer B } } } ? B
 *   : O extends { requestBody?: { content: { 'application/json': infer B } } } ? B : never} Body
 */

/**
 * JSON body of the operation's success response (200, else 201; `unknown` when untyped).
 * @template O
 * @typedef {O extends { responses: { 200: { content: { 'application/json': infer R } } } } ? R
 *   : O extends { responses: { 201: { content: { 'application/json': infer R } } } } ? R : unknown} Success
 */

/**
 * Methods a path supports.
 * @template {keyof Paths} P
 * @typedef {{ [M in Method]: Paths[P][M] extends undefined | never ? never : M }[Method]} MethodsOf
 */

/**
 * @template {keyof Paths} P
 * @template {MethodsOf<P>} M
 * @param {M} method
 * @param {P} path the path as written in the spec, e.g. '/api/v1/users/{user_id}/values'
 * @param {{ path?: PathParams<Op<P, M>>, query?: Record<string, string | number | boolean | undefined>,
 *   body?: Body<Op<P, M>>, token?: string, idempotent?: boolean, idempotencyKey?: string, ifMatch?: string }} [options]
 * @returns {Promise<Success<Op<P, M>>>}
 */
export function apiCall(method, path, options = {}) {
  const { path: params = {}, query, ...rest } = options;
  const values = /** @type {Record<string, string | number>} */ (params);
  let url = String(path).replace(/\{(\w+)\}/g, (_, name) => {
    if (values[name] === undefined || values[name] === null) throw new Error(`apiCall: missing path parameter ${name}`);
    return encodeURIComponent(String(values[name]));
  });
  if (query) {
    const search = new URLSearchParams();
    Object.entries(query).forEach(([key, value]) => { if (value !== undefined) search.set(key, String(value)); });
    const text = search.toString();
    if (text) url += `?${text}`;
  }
  return request(method.toUpperCase(), url, rest);
}
