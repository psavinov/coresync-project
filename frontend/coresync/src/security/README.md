# Security headers

[`headers.js`](headers.js) is the one source for the web app's headers, including the Content Security Policy. The production
preview and the web image use it (the dev server doesn't); the image gets it through [`frontend/coresync/scripts/write-nginx-headers.mjs`](../../scripts/write-nginx-headers.mjs).

A new outside address (script, image, API) has to be allowed here, and nowhere else. The API sets its own headers in
[`backend/src/util/security_headers.py`](../../../../backend/src/util/security_headers.py).
