# Design gallery

[`DesignGallery.js`](DesignGallery.js) shows every shared component and state on one page, in both themes. It exists only on the dev server: the
build fails if it ends up in production ([`frontend/coresync/scripts/check-no-pseudo.mjs`](../../scripts/check-no-pseudo.mjs)).

Add new shared components here. The screenshot tests use this page. Rules: [design system](../../../../docs/design-system.md).
