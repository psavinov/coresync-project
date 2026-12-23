# App configuration endpoint (I-15.11)

`GET /api/v1/app-config` — public, no login, cacheable (`Cache-Control: public, max-age=300`, ETag → 304).
Native apps call it on launch, before signing in.

```json
{"api_version": "1",
 "platforms": {"ios": {"min_supported_version": "1.2.0", "latest_version": "1.4.1", "store_url": "https://…"},
               "android": {"min_supported_version": "1.1.0", "latest_version": "1.4.0", "store_url": null}},
 "features": ["calendar_feed", "social"],
 "maintenance": {"message": null}}
```

`?platform=ios|android&version=1.2.3` adds `"update": "required" | "recommended" | "none"`: below the minimum
the app should block with a link to the store; below the latest it may suggest updating. Unset versions never
force an update. Bad query → 400 `BAD_REQUEST`.

Settings (`backend/.env`): `APP_MIN_VERSION_IOS`, `APP_MIN_VERSION_ANDROID`, `APP_LATEST_VERSION_IOS`,
`APP_LATEST_VERSION_ANDROID`, `APP_STORE_URL_IOS`, `APP_STORE_URL_ANDROID`, `APP_FEATURE_HINTS` (comma-separated
keys, e.g. `social,calendar_feed`), `APP_MAINTENANCE_MESSAGE`. Versions are PEP 440 / semver-like and checked at
startup (minimum ≤ latest). Raise the minimum when an API change breaks older builds (see `make api-diff`).
