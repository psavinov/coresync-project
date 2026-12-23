# Email templates (MJML)

Sources: `src/<template>/<lang>.mjml` (HTML) and `src/<template>/<lang>.txt` (plain text; the first
line is `Subject: …`). Shared pieces live in [`src/_partials/`](src/_partials/README.md). Placeholders are Jinja2 (`{{ name }}`),
filled in by `backend/src/email_delivery/templates.py`. In the `.mjml` file, use `{{ subject }}` as the
`<mj-title>`; the subject comes from the `.txt` file.

```bash
cd backend/email-templates
npm ci
npm run build     # writes ../src/email_delivery/compiled/** (commit the result)
npm run check     # fails if the compiled output is out of date (quality gate)
```

Preview while developing (DEV_MODE only): http://localhost:8000/dev/emails/<template>?lang=ru

Every template needs `en`; `ru` and `es` fall back to `en` until translated. Emails are always light themed.
