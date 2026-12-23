# Security scan settings

Used by [`scripts/zap-scan.sh`](../zap-scan.sh) (`make zap`), which scans our own local stack with OWASP ZAP.

| File | Contents |
|------|----------|
| [`openapi_spec.py`](openapi_spec.py) | Describes the API's routes for the scanner |
| [`rules.tsv`](rules.tsv) | Rules that are ignored or changed, each with a reason |

Findings and decisions: [triage](../../docs/security/zap-triage.md). Scan only systems you own.
