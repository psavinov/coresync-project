# Light and dark

| File | Contents |
|------|----------|
| [`ThemeContext.js`](ThemeContext.js) | The choice: light, dark or like the system |
| [`ThemeSwitcher.js`](ThemeSwitcher.js) | The switch |
| [`headScript.js`](headScript.js) | Sets the theme before the first paint |
| [`valuePalette.js`](valuePalette.js) | Value colours that work in both themes |

`headScript.js` must stay identical to the script in [`frontend/coresync/index.html`](../../index.html): the security policy allows exactly that text.
The colours are in [`frontend/coresync/src/styles/`](../styles/README.md).
