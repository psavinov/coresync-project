# What's new

[`index.js`](index.js) loads the changelog that users see, and decides when the "What's new" badge shows. The texts are one Markdown file per
language: [`content/en.md`](content/en.md), [`content/ru.md`](content/ru.md), [`content/es.md`](content/es.md).

Add an entry in all three languages when users will notice a change. Changes for API clients go into
[`backend/api-contract/CHANGELOG.md`](../../../../backend/api-contract/CHANGELOG.md) instead.
