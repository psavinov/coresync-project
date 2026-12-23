# Common components

The building blocks of the interface. See them all, in both themes, on the design gallery page of the dev server
([`frontend/coresync/src/design/`](../../design/README.md)); the rules are in the [design system](../../../../../docs/design-system.md).

| Use | Components |
|-----|------------|
| Actions and labels | [`Button.js`](Button.js), [`Chip.js`](Chip.js), [`Icon.js`](Icon.js), [`MoreOptions.js`](MoreOptions.js) |
| Forms | [`Combobox.js`](Combobox.js), [`DateField.js`](DateField.js), [`ColorPicker.js`](ColorPicker.js), [`FieldHelp.js`](FieldHelp.js), [`FormErrors.js`](FormErrors.js), [`DismissibleError.js`](DismissibleError.js), [`PasswordStrengthMeter.js`](PasswordStrengthMeter.js), [`BotCheck.js`](BotCheck.js), [`altchaWidget.js`](altchaWidget.js) |
| Dialogs and editors | [`DialogShell.js`](DialogShell.js), [`EditorSurface.js`](EditorSurface.js) |
| Loading and empty | [`Skeleton.js`](Skeleton.js), [`Loader.js`](Loader.js), [`LoadingOverlay.js`](LoadingOverlay.js), [`EmptyState.js`](EmptyState.js) |
| Messages | [`Notice.js`](Notice.js), [`UpgradePrompt.js`](UpgradePrompt.js), [`ErrorBoundary.js`](ErrorBoundary.js) |
| Pictures and decoration | [`Avatar.js`](Avatar.js), [`Logo.js`](Logo.js), [`OrbitDivider.js`](OrbitDivider.js), [`Reveal.js`](Reveal.js) |
| Google sign-in | [`WithGoogle.js`](WithGoogle.js) |

A new shared component needs keyboard support, an accessible name, both themes, an entry in the gallery and a test.
