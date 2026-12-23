# App configuration endpoint

`GET /api/v1/app-config`: what a native app needs before anything else. It is public, cacheable and contains no user
data. The code is [`controller.py`](controller.py); the fields are described in [app configuration](../../../docs/api/app-config.md).
