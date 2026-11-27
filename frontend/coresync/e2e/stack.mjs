// Isolated docker compose stack for the E2E suite (I-12.15).
//   node e2e/stack.mjs up      build + start api, events, worker, scheduler, mongo, redis, mailpit; wait for /health/ready
//   node e2e/stack.mjs reset   wipe the E2E database and mailbox (volumes) and start again
//   node e2e/stack.mjs down    stop and remove the E2E containers and volumes
// Project `coresync-e2e` with the ports from e2e.env, so the everyday stack (project `coresync`) keeps running.
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { E2E } from './config.js';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '../../..');
const compose = (...args) => execFileSync('docker', ['compose', '-p', 'coresync-e2e', '--env-file', path.join(here, 'e2e.env'),
  '-f', path.join(repo, 'docker-compose.yml'), ...args], { stdio: 'inherit', cwd: repo });

export async function waitForReady(timeoutMs = 120_000) {
  const deadline = Date.now() + timeoutMs;
  let last = '';
  while (Date.now() < deadline) {
    try {
      const res = await fetch(`${E2E.api}/health/ready`);
      const body = await res.json();
      if (res.ok && body.status === 'ok') return body;
      last = JSON.stringify(body);
    } catch (error) {
      last = error.message;
    }
    await new Promise((r) => setTimeout(r, 1000));
  }
  throw new Error(`E2E API at ${E2E.api} not ready after ${timeoutMs / 1000}s: ${last}`);
}

const SERVICES = ['mongo', 'redis', 'mailpit', 'migrate', 'api', 'events', 'worker', 'scheduler'];

async function main(command) {
  if (command === 'up') {
    compose('up', '-d', '--build', '--wait', '--wait-timeout', '180', ...SERVICES.filter((s) => s !== 'migrate'));
    console.log('ready:', JSON.stringify(await waitForReady()));
  } else if (command === 'reset') {
    compose('down', '-v', '--remove-orphans');
    await main('up');
  } else if (command === 'down') {
    compose('down', '-v', '--remove-orphans');
  } else {
    console.error('usage: node e2e/stack.mjs up|reset|down');
    process.exit(2);
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  main(process.argv[2]).catch((error) => { console.error(error.message); process.exit(1); });
}
