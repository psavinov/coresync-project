# Styles

| File | Contents |
|------|----------|
| [`tokens.css`](tokens.css) | Colours, spacing and type for both themes. Start here |
| [`bootstrap.scss`](bootstrap.scss) | The parts of Bootstrap we use |
| [`base.css`](base.css), [`utilities.css`](utilities.css) | Page defaults and small helper classes |
| [`fonts.css`](fonts.css), [`vendor.css`](vendor.css) | Fonts; adjustments of libraries |
| [`palette.js`](palette.js), [`contrast.js`](contrast.js) | Colours for values, and the contrast calculation |

Styles of one component live next to it as `Name.module.css`. Colours outside `tokens.css` fail the lint. After changing a token,
run `npm run check:contrast`. Rules: [design system](../../../../docs/design-system.md).
