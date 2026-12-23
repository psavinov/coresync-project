# Load tests

Both tests run on the isolated `coresync-e2e` stack, never on real data.

| File | Contents |
|------|----------|
| [`run_k6.sh`](run_k6.sh) | API load with k6: [`k6/baseline.js`](k6/baseline.js), users from [`k6/seed_users.py`](k6/seed_users.py) |
| [`run_sse_load.sh`](run_sse_load.sh), [`sse_load.py`](sse_load.py) | Many open live connections, and how fast messages arrive |
| [`docker-compose.k6.yml`](docker-compose.k6.yml), [`docker-compose.sse-load.yml`](docker-compose.sse-load.yml) | Additions to the stack for these tests |

Results so far: [performance baseline](../../docs/performance-baseline.md).
