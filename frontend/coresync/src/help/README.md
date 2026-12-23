# Help center

[`pages.js`](pages.js) lists the pages and loads them. The texts are Markdown, `content/<lang>/<slug>.md`, turned into HTML during the build.

To add a page: add its slug in `pages.js` and one file per language (`en`, `ru`, `es`). A test compares the folders with the list,
so don't put other files there. Only a small part of Markdown is supported: see [`frontend/coresync/scripts/markdown.mjs`](../../scripts/markdown.mjs).
