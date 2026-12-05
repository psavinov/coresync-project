// @ts-check
/* eslint-disable */
// I-15.07 acceptance: each misuse below must be a type error. `npm run typecheck` fails if any line stops erroring
// (an unused @ts-expect-error is itself an error). Never imported; only tsc reads this file.
import { apiCall } from '../typed';

export async function misuse() {
  // @ts-expect-error unknown path
  apiCall('get', '/api/v1/users/{user_id}/valuez', { path: { user_id: 'u1' } });
  // @ts-expect-error method the path doesn't support
  apiCall('put', '/api/v1/users/{user_id}/values/{value_id}', { path: { user_id: 'u1', value_id: 'v1' } });
  // @ts-expect-error missing path parameter
  apiCall('patch', '/api/v1/users/{user_id}/values/{value_id}', { path: { user_id: 'u1' }, body: {} });
  // @ts-expect-error wrong field type in the body
  apiCall('patch', '/api/v1/users/{user_id}/values/{value_id}', { path: { user_id: 'u1', value_id: 'v1' }, body: { weight: 'heavy' } });
  // @ts-expect-error unknown field in the body
  apiCall('patch', '/api/v1/users/{user_id}/goals/{goal_id}', { path: { user_id: 'u1', goal_id: 'g1' }, body: { titel: 'x' } });

  const value = await apiCall('patch', '/api/v1/users/{user_id}/values/{value_id}',
    { path: { user_id: 'u1', value_id: 'v1' }, body: { title: 'Health' } });
  /** @type {string} */
  const color = value.color;                       // typed response
  // @ts-expect-error not a field of the response
  value.colour;
  return color;
}
