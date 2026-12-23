# Shared email parts

Included by every template with `<mj-include>`, so a change here changes all emails.

| File | Contents |
|------|----------|
| [`head.mjml`](head.mjml) | Fonts, colours and default styles |
| [`header.mjml`](header.mjml) | The logo bar |
| [`footer.mjml`](footer.mjml) | The closing lines and links |

After an edit, run `npm run build` in [`backend/email-templates/`](../../README.md) and commit the compiled files too.
