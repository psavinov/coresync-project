// Prepares the E2E database (coresync_e2e only) for the test-plan specs:
// * turns the dark `social` rollout flag on for everyone, not only the `beta` cohort (Community, plan 15 and SEC-007) — global-teardown turns it off again;
// * imports the sample GeoNames cities so the city search (SOC-015..020) has data;
// * generates the upload fixtures in ./files.
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { py } from './fx.mjs';
import { makeFiles } from './make-files.mjs';

const SAMPLE = fileURLToPath(new URL('../../backend/test/fixtures/geonames/cities_sample.txt', import.meta.url));

export default async function globalSetup() {
  makeFiles();
  py(`db.flags.update_one({'_id': 'social'}, {'$set': {'enabled': True, 'rollout': 100, 'targeting.cohorts': [], 'updated_by': 'testplans-specs'}, '$inc': {'version': 1}})`);
  execFileSync('docker', ['cp', SAMPLE, 'coresync-e2e-api-1:/tmp/cities_sample.txt']);
  py(`from places.importer import run_import\nprint(run_import(db, '/tmp/cities_sample.txt', None))`);
  await new Promise((r) => setTimeout(r, 31_000));   // flag cache TTL (flags/service.py CACHE_TTL = 30 s)
}
