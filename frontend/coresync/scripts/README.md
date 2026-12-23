# Frontend scripts

Most run through `npm run …`; see the command list in [`frontend/coresync/`](../README.md).

| Script | What it does |
|--------|--------------|
| [`check-budget.mjs`](check-budget.mjs) | Fails a build whose CSS, fonts or first JavaScript are too big |
| [`check-no-pseudo.mjs`](check-no-pseudo.mjs) | Fails a build that contains development-only pages |
| [`check-contrast.mjs`](check-contrast.mjs) | Checks the contrast of the design colours |
| [`i18n-check.mjs`](i18n-check.mjs) | Missing or unused texts, matching placeholders |
| [`i18n-transfer.mjs`](i18n-transfer.mjs) | Export and import texts for translators |
| [`audit.mjs`](audit.mjs) | Known vulnerabilities in production packages |
| [`markdown.mjs`](markdown.mjs) | Turns help and legal pages into HTML during the build |
| [`write-nginx-headers.mjs`](write-nginx-headers.mjs) | Writes the security headers for the web image |
| [`build-brand-icons.mjs`](build-brand-icons.mjs), [`build-hero.py`](build-hero.py), [`build-images.sh`](build-images.sh) | Rebuild icons and photos |
| [`sync-one-pager.mjs`](sync-one-pager.mjs) | Copies the newest one-pager into the public files |
