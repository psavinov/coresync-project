# Security scans

Summaries of the scans made during the review. The raw output isn't in git.

| File | Contents |
|------|----------|
| [`baseline/SUMMARY.md`](baseline/SUMMARY.md) | Automated tools at the start of the review |
| [`sr24/NOTES.md`](sr24/NOTES.md) | Dynamic tests against a running stack |

Problems found here became [findings](../Findings/README.md). To scan again: `make security`, `make image-scan` and `make zap`.
