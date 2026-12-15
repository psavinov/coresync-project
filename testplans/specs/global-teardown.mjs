// Leaves the E2E database's `social` flag dark again, as seeded.
import { py } from './fx.mjs';

export default async function globalTeardown() {
  py(`db.flags.update_one({'_id': 'social'}, {'$set': {'enabled': False, 'rollout': 0, 'targeting.cohorts': ['beta'], 'updated_by': 'testplans-specs'}, '$inc': {'version': 1}})`);
}
