# API contract

The public `/api/v1` contract as it was last released, so that a breaking change can't slip in unnoticed.

| File | Contents |
|------|----------|
| [`openapi.snapshot.json`](openapi.snapshot.json) | The baseline OpenAPI spec. Generated, never edited by hand |
| [`CHANGELOG.md`](CHANGELOG.md) | What changed for API clients, and how to acknowledge a breaking change |

```sh
make api-diff        # compare the current code with the snapshot; fails on an unacknowledged breaking change
make api-snapshot    # after a release: the current spec becomes the baseline
```

More: [how the spec is generated](../../docs/api/openapi.md), [versioning rules](../../docs/api/versioning.md).
