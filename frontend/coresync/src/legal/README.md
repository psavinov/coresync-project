# Legal pages

Privacy policy, terms and cookie policy.

| File | Contents |
|------|----------|
| [`pages.js`](pages.js) | The documents and how they load |
| [`entity.json`](entity.json), [`entity.js`](entity.js) | Who runs CoreSync. **Placeholders until launch**: see [legal entity](../../../../docs/legal-entity.md) |

The texts are Markdown, `content/<lang>/<document>.md`. A change that matters to users also needs a new version in
`LEGAL_VERSIONS`, so that the app asks again. Don't put other files into those folders: a test compares them with the list.
