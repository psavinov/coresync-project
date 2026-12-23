# 1. Strings & localization plan (EN default, RU, ES)

**Status:** implemented · [tracker](Decomposition-internal/PROGRESS.md)

The text below is the original plan. "Today" and "current" describe the app before it was implemented.

> **Third-party services policy:** in-house and self-hosted open-source options are the default in this plan. Paid, free-tier or cloud services mentioned here are **last-resort alternatives only**: there's no need to implement them without the author's explicit consent. (Exceptions: the deployment platform choice in plan 0 §5, and Stripe for payments.)

## 1.1 Inventory (what must be translated)

| Source | Where | Count (approx.) |
|--------|-------|-----------------|
| UI strings (labels, buttons, helper text, errors, confirmations) | ~30 React components | **~210** |
| Report headings, explanations and descriptions | `ReportDisplay.js` | ~20 (long texts) |
| Motivational quotes | `util/constants/popular{Value,Goal,Action}Quotes.js` | ~135 |
| Value catalogue (title, description, keywords) | `default_values` collection | 49 × 3 fields |
| Backend error/info messages shown to users | controllers, `util/http.py` | ~45 |
| Landing copy (Home/About/Contact) | `Main.js`, `About.js`, `Contact.js` | ~10 (long) |
| `index.html` title/description, PWA manifest | static | 3 |
| Future: suggestions catalogue (plan 3), emails (verification/reset/reminders) | — | thousands / ~10 templates |

## 1.2 English wording review

Principles: **short, plain, friendly, second person ("you"), one idea per sentence, verbs on buttons, consistent terms.** Helper text is at most one sentence; longer explanations go behind a "?" tooltip or a "Learn more" link.

### Glossary (fixes inconsistent terms)

| Concept | Today (mixed) | Use (EN) | RU | ES |
|---------|---------------|----------|----|----|
| Value | Value / core value | **Value** | Ценность | Valor |
| Goal | Goal | **Goal** | Цель | Meta |
| Child goal | child goal / children goals | **Sub-goal** | Подцель | Submeta |
| Action / reminder | action, action item, action reminder, reminder | **Action** (the reminder is a property) | Действие | Acción |
| Importance | Weight | **Importance** (1–5) | Важность | Importancia |
| Target levels | min. / 100% / max., minimum/acceptable/maximum, "ideal or optimal" | **Minimum / Target / Stretch** | Минимум / Норма / Максимум | Mínimo / Esperado / Máximo |
| Goal without deadline | Lifetime goal | **Ongoing goal** | Бессрочная цель | Meta sin fecha límite |
| Achieved | achieved | **Achieved** | Достигнута | Lograda |
| Report | My CoreSync Report / CoreSync Report | **Report** / "My report" | Отчёт / «Мой отчёт» | Informe / «Mi informe» |
| Log in / out (verb) | Login, Logout, Signup used as verbs | **Log in / Log out / Sign up** (verbs), "Login" only as a noun | Войти / Выйти / Зарегистрироваться | Iniciar sesión / Cerrar sesión / Registrarse |
| Brand | CORESYNC / CoreSync | **CoreSync** (logo artwork excepted) | CoreSync | CoreSync |

> "Goal" in Spanish: **Meta** rather than *Objetivo*, because "Objetivo" collides with the middle target level ("Esperado" avoids it too). It's natural in both Spain and Latin America.

### Typos, grammar and clarity fixes (current → proposed EN)

| # | File | Current | Proposed |
|---|------|---------|----------|
| 1 | Contact | "Any questions / proposals / complains? Let's get it touch!" | "Questions, ideas or feedback? Get in touch!" |
| 2 | Signup | "Already have account?" | "Already have an account?" |
| 3 | Signup / Login titles | "CORESYNC Signup" / "CORESYNC Login" | "Create your account" / "Log in to CoreSync" |
| 4 | Signup | "Use Google account to signup" | "Sign up with Google" |
| 5 | Signup | "Agree with terms and conditions" | "I agree to the Terms and Conditions" (linked) |
| 6 | Header/ProfileBar | "Login", "Sign Up", "Logout", "Logout everywhere" | "Log in", "Sign up", "Log out", "Log out on all devices" |
| 7 | ValueEditor | "Choose a value from our default values catalog.Just start typing…" (missing space, long) | "Start typing to find a value. Can't find it? Add your own." |
| 8 | ValueEditor | "Value color helps you to distinguish it (and also it's goals and actions)…" | "The colour marks this value and its goals and actions." |
| 9 | Value/GoalEditor | "Weight indicates the importance… minimum of 1(less important) and a maximum of 5(more important)." | "How important is this to you? 1 = a little, 5 = a lot." |
| 10 | ValueEditor | "Choose value Color" | "Choose a colour" |
| 11 | ValueEditor | two different duplicate-title messages | one: "You already have a value with this name." |
| 12 | GoalEditor | "Set Deadline" | "Set a deadline" |
| 13 | GoalEditor | "A deadline transforms a dream into a goal… Lifetime goals don't have a deadline." | "A deadline turns a wish into a plan. Leave it off for ongoing goals." |
| 14 | GoalEditor | three long target help texts ("The baseline threshold representing…") | Minimum: "The least you'd be happy with." Target: "What success looks like." Stretch: "Your best-case result." |
| 15 | GoalEditor | "Enter the title of the goal you want to add, typically one phrase should be enough…" | "Describe your goal in a few words." |
| 16 | GoalCard | "No minimum target set for this goal!" (×3 variants) | "No minimum yet" / "No target yet" / "No stretch yet" (+ "Add" link) |
| 17 | GoalCard | "Add acceptable target reminder", "Show minimum target action reminders" | "Add action" / "Show actions (3)" |
| 18 | GoalsDisplay | "No goals found for this value, you can create one!" | "No goals here yet. Create your first one!" |
| 19 | ValuesDisplay | "You don't have any values for now, create one would be a good start!" | "You have no values yet. Adding one is a great start!" |
| 20 | Report | "More than a half of your goals are high-priority goals" | "More than half of your goals are high priority" |
| 21 | Report | "It makes sense to prioritize more goals / action items you have related to this value. There is not enough keeping in mind the importance of the value." (garbled) | "This value matters a lot to you, but your goals don't reflect it yet. Consider adding a goal or an action." |
| 22 | Report | "It seems that there is too much effort to reach the goal which is not super-important for you…" | "You're investing more here than this value's importance suggests. Is that intentional?" |
| 23 | Report | "There are no goals for this value, it is either not important at all or you need to set some goals for it." (comma splice) | "No goals yet. Add one, or lower this value's importance." |
| 24 | Report | "You have some values without corresponding goals" / "…goals with missed deadline" / "…missing acceptance criteria" | "Values without goals" / "Overdue goals" / "Goals without clear targets" |
| 25 | Report | "Values insights" | "Values overview" |
| 26 | Report | long research-style paragraphs ("Establishing clear measurement criteria…") | 1–2 plain sentences each (see plan 2) |
| 27 | Settings | "Subscribe to the latest project news" / "Don't worry, we aren't going to spam you…" | "Send me CoreSync news" / "Only important updates, never spam." |
| 28 | Settings | "Error retrieving address" | "We couldn't find your address." |
| 29 | Settings | "We are not going to share your gender with anyone…" | "Private. Only used to personalise your report." |
| 30 | CanvasToolbar | "Actions..." (menu that *adds* things) | "Add ▾" |
| 31 | Header | "Actions for today" | "Today's actions" |
| 32 | Main | "Empowering personal growth through aligned goals, values, and purpose-driven action" | "Set goals that match what matters to you, and follow through." |
| 33 | About | three paragraphs of purple prose ("myriad demands", "true north", "guiding star") | Rewrite in 3 short paragraphs: problem → how CoreSync helps → what you get |
| 34 | Quotes | Some attributions are doubtful (e.g. "Values are like fingerprints…" credited to Elvis Presley) | Verify every attribution; drop the ones that can't be verified |
| 35 | BE messages | "Something went wrong, please try again." used for both captcha failure and server errors | Specific codes: `CAPTCHA_FAILED`, `SERVER_ERROR`, … (see 1.4) |

The full rewritten EN catalogue is produced as the first deliverable (`en/*.json`, see 1.3) and reviewed by a native speaker before translation starts.

## 1.3 i18n architecture

### Library: **react-i18next** (i18next)
- Mature, small, supports **namespaces, lazy loading, interpolation, context, and CLDR plurals through `Intl.PluralRules`**. Russian needs `one / few / many / other` (`1 цель, 2 цели, 5 целей`); i18next handles this with the `_one/_few/_many/_other` key suffixes, with no ICU parser needed.
- Alternative considered: FormatJS/react-intl (ICU messages). It's equally capable but more verbose, and translators must learn the ICU syntax. i18next is simpler for a small team.

### "Props file" vs better format
Java-style `.properties` files are flat, have no nesting, use ISO-8859-1 escaping, and need custom tooling in JS. **Use JSON resources per locale and namespace** instead:

```
src/locales/
  en/common.json  en/auth.json  en/canvas.json  en/report.json  en/settings.json  en/landing.json  en/errors.json
  ru/…            es/…
```

```json
// en/canvas.json
{
  "goal": {
    "count_one": "{{count}} goal",
    "count_other": "{{count}} goals",
    "editor": {
      "title_new": "New goal",
      "deadline": { "toggle": "Set a deadline", "help": "A deadline turns a wish into a plan. Leave it off for ongoing goals." }
    }
  },
  "target": { "min": "Minimum", "mid": "Target", "max": "Stretch", "min_short": "Min", "max_short": "Max" }
}
```

- **Keys are semantic** (`goal.editor.deadline.help`), not the English text, so wording changes don't break translations.
- **`_short` variants** exist for tight slots (toolbar, cards, breadcrumbs).
- Locales are loaded lazily with Vite dynamic `import()` (`i18next-resources-to-backend`), so only the active language is downloaded.
- Extraction and checks: `i18next-parser` in CI finds keys used in code but missing from `en`. A unit test asserts **every locale has exactly the same keys as `en`** and the same `{{placeholders}}`.
- Translation workflow (**in-house, default**): JSON files live in the repo and are reviewed in PRs. Small scripts handle the rest: `npm run i18n:check` (key and placeholder parity, missing and unused keys), and `i18n:export` / `i18n:import` (one CSV/XLSX per language, for translators who don't use git). A **self-hosted** open-source TMS (Tolgee, free when self-hosted) only if CSV round-trips become painful. Cloud TMS services (Tolgee Cloud, Crowdin, Lokalise) are a last resort and need the author's explicit consent.

### Language detection and persistence
Priority: **profile `language` (server)** → `localStorage['coresync.lang']` → `navigator.languages` (first of `en|ru|es`) → **`en`**.
- New backend field `users.language` (enum `en|ru|es`), sent at sign-up and editable in Settings. It's also used for emails (plan 0, §3 gap 2).
- `<html lang>` and `document.title` are updated on change; `Accept-Language` is sent by the API client.

### Language selector (top toolbar)
- **Placement:** in `Header`, right side, before Log in/Sign up or the profile menu. On mobile it goes inside the burger menu, at the top. It's also available on the canvas toolbar (the header is shared).
- **Look:** compact dropdown button showing the ISO code with a globe icon: `🌐 EN ▾`. Options are listed in their own language: **English · Русский · Español** (never flags, since languages aren't countries).
- **Accessibility:** `<button aria-label="Language: English" aria-haspopup="listbox">`; options carry `lang="ru"`/`lang="es"`; fully keyboard-operable (react-bootstrap Dropdown).
- **Behaviour:** switches instantly with no reload. When logged in, it PATCHes `language` on the profile.

### Dates, numbers, plurals
- `src/util/dates.js` gets the date-fns locale (`enUS`, `ru`, `es`) from i18n: `format(date, 'P', { locale })` → `05/10/2024` · `10.05.2024` · `10/05/2024`.
- The date picker (react-day-picker) receives the same locale; the week starts on Monday for ru/es.
- Numbers (scores, percentages) use `Intl.NumberFormat(lang)` (`0.5` vs `0,5`).

### Backend messages
- Every error response keeps `message` (English, for logs and API clients) and gains a stable **`code`**: `{"code": "EMAIL_TAKEN", "message": "...", "error": "Bad Request"}`.
- The FE maps `errors.EMAIL_TAKEN` to the translation, falling back to `message`.
- Pydantic validation errors return `code: "VALIDATION_ERROR"` plus `fields: [{field, rule, params}]`, and the FE renders "Importance must be between 1 and 5" from the template `errors.validation.range`.
- **Report insights** become codes with parameters, translated in the FE (plan 2).
- **Catalogue and suggestions** are localized server-side through `?lang=` (plan 3).
- **Emails** (future) use per-language templates (Jinja2) chosen from `users.language`.

### Quotes
Don't machine-translate quotes. For each locale, keep a **curated list** with well-known published translations of the same authors (e.g. Einstein, Seneca, Tolstoy), plus local authors where natural (Cervantes, Chekhov). Quotes move into `locales/<lang>/quotes.json`, so the lists may differ in length.

## 1.4 Translations of key strings, with fit check

Expansion budget: **RU ≈ +15–35 %, ES ≈ +15–30 %** compared with English. Russian words are long, so hyphenation and line breaks matter more there.

| Slot (max width) | EN | RU | ES | Fit rule |
|------------------|----|----|----|----------|
| Header nav | Home · About · Contact | Главная · О нас · Контакты | Inicio · Acerca de · Contacto | ≤ 10 chars each ✔ |
| Header buttons | Log in · Sign up | Войти · Регистрация | Entrar · Registrarse | `Регистрация`/`Registrarse` are 11 chars: the button gets `white-space:nowrap` with padding reduced at <400 px ✔ |
| Hero title | Welcome to CoreSync | Добро пожаловать в CoreSync | Bienvenido a CoreSync | wraps to 2 lines on mobile ✔ |
| Hero CTA (anon / user) | Get started · Keep improving | Начать · Продолжить | Empezar · Continuar | shorter than EN ✔ |
| Value card (150 px) | 3 goals | 3 цели (1 цель, 5 целей) | 3 metas | plural keys ✔ |
| Value card title | e.g. Personal development | Личностный рост | Desarrollo personal | 2 lines max + ellipsis + `title` tooltip |
| Toolbar menu | Add ▾ | Добавить ▾ | Añadir ▾ | ✔ |
| Toolbar menu items | Add value · Add goal · Add sub-goal · Show goals | Добавить ценность · Добавить цель · Добавить подцель · Показать цели | Añadir valor · Añadir meta · Añadir submeta · Ver metas | dropdown, so width is free ✔ |
| Toolbar report button | My report | Мой отчёт | Mi informe | `_short`; the long "My CoreSync report" is shown only ≥ 992 px |
| Breadcrumb | Values › Family › Goals | Ценности › Семья › Цели | Valores › Familia › Metas | ✔ |
| Target labels (pill) | Min · Target · Stretch | Мин. · Норма · Макс. | Mín. · Esperado · Máx. | pills use `_short` ✔ |
| Goal card | Ongoing goal | Бессрочная цель | Sin fecha límite | ≤ 16 chars ✔ |
| Goal card | Mark as achieved / not achieved | Отметить как достигнутую / недостигнутую | Marcar como lograda / no lograda | tooltip only ✔ |
| Toggle | Hide achieved goals | Скрыть достигнутые цели | Ocultar metas logradas | ✔ |
| Editor buttons | Save · Close · Cancel | Сохранить · Закрыть · Отмена | Guardar · Cerrar · Cancelar | ✔ |
| Editor field | Importance: 4 | Важность: 4 | Importancia: 4 | ✔ |
| Editor help | How important is this to you? 1 = a little, 5 = a lot. | Насколько это важно для вас? 1 — немного, 5 — очень. | ¿Qué importancia tiene para ti? 1 = poca, 5 = mucha. | 1 line at ≥ 576 px |
| Deadline toggle/help | Set a deadline · A deadline turns a wish into a plan. Leave it off for ongoing goals. | Установить срок · Срок превращает мечту в план. Для бессрочных целей не указывайте его. | Fijar fecha límite · Una fecha límite convierte un deseo en un plan. Déjala vacía para metas sin fecha. | ✔ |
| Target help | The least you'd be happy with · What success looks like · Your best-case result | Минимум, которым вы будете довольны · Как выглядит успех · Лучший возможный результат | Lo mínimo que te dejaría satisfecho · Cómo se ve el éxito · Tu mejor resultado posible | ✔ |
| Action editor | Repeat · Daily / Weekly / Every 2 weeks / Monthly / Yearly | Повторять · Ежедневно / Еженедельно / Раз в 2 недели / Ежемесячно / Ежегодно | Repetir · Diario / Semanal / Cada 2 semanas / Mensual / Anual | ✔ |
| Action editor | Add to my Google Calendar · Notify me | Добавить в Google Календарь · Напоминать мне | Añadir a Google Calendar · Avisarme | ✔ |
| Bell popover | Today's actions · No actions for today · Skip today · Don't remind again | Действия на сегодня · На сегодня ничего нет · Пропустить сегодня · Больше не напоминать | Acciones de hoy · Nada para hoy · Saltar hoy · No recordar más | icon tooltips ✔ |
| Profile menu | My CoreSync · Settings · Log out · Log out on all devices | Мой CoreSync · Настройки · Выйти · Выйти на всех устройствах | Mi CoreSync · Ajustes · Cerrar sesión · Cerrar sesión en todos los dispositivos | dropdown ✔ |
| Login | Log in to CoreSync · Don't have an account yet? Sign up! | Вход в CoreSync · Ещё нет аккаунта? Зарегистрируйтесь! | Inicia sesión en CoreSync · ¿Aún no tienes cuenta? ¡Regístrate! | ✔ |
| Sign-up | Create your account · Already have an account? Log in! · I agree to the Terms and Conditions | Создайте аккаунт · Уже есть аккаунт? Войдите! · Я принимаю Условия использования | Crea tu cuenta · ¿Ya tienes cuenta? ¡Inicia sesión! · Acepto los Términos y condiciones | ✔ |
| Validation | Please enter a valid email address. · Password must be at least 8 characters. · Passwords do not match. | Введите корректный адрес эл. почты. · Пароль должен содержать не менее 8 символов. · Пароли не совпадают. | Introduce un correo electrónico válido. · La contraseña debe tener al menos 8 caracteres. · Las contraseñas no coinciden. | alerts wrap ✔ |
| Report headings | Values overview · Values without goals · Overdue goals · Goals without clear targets | Обзор ценностей · Ценности без целей · Просроченные цели · Цели без чётких критериев | Resumen de valores · Valores sin metas · Metas vencidas · Metas sin criterios claros | ✔ |
| Report status chips | Aligned · Needs attention · Over-invested · No goals | Сбалансировано · Требует внимания · Перекос усилий · Нет целей | Equilibrado · Requiere atención · Exceso de esfuerzo · Sin metas | chip max 18 chars ✔ |
| Report CTA | Add a goal · Set targets · Update deadline · Save as PDF | Добавить цель · Задать критерии · Изменить срок · Сохранить в PDF | Añadir meta · Definir criterios · Cambiar fecha · Guardar como PDF | ✔ |
| Empty states | You have no values yet. Adding one is a great start! | У вас пока нет ценностей. Добавьте первую — это отличное начало! | Aún no tienes valores. ¡Añadir uno es un gran comienzo! | ✔ |
| Contact | Questions, ideas or feedback? Get in touch! | Вопросы, идеи или отзывы? Напишите нам! | ¿Preguntas, ideas o comentarios? ¡Escríbenos! | ✔ |
| Language selector | Language · English / Русский / Español | Язык | Idioma | ✔ |

Tone decisions:
- **RU:** polite **«вы»** in lowercase (neutral, standard for consumer apps); "ё" is used consistently (отчёт, ещё). Avoid anglicisms where a common word exists (*«цель»*, not *«гол»*).
- **ES:** informal **«tú»** (usual for consumer apps in Spain and Latin America), neutral vocabulary (`correo electrónico`, not `email`/`mail`; `ajustes` rather than `configuración` for shortness), no *vosotros* forms, so it works for LatAm too.
- Gendered forms: adjectives refer to "la meta" or "la цель" (feminine in both languages), so "Lograda / Достигнута" agree. Avoid addressing the user with gendered adjectives (use "Bienvenido a CoreSync" → **"Te damos la bienvenida a CoreSync"** if gender neutrality is preferred; decide with a native reviewer).

## 1.5 Layout safeguards for longer strings
1. **Pseudo-locale `en-XA`** in development: wraps strings in brackets, accents them and pads +40 % (`[Ŝàvé ~~~~]`). It reveals hard-coded text and truncation immediately.
2. CSS: `overflow-wrap:anywhere` plus `hyphens:auto` (with the correct `lang` attribute) for cards and titles; buttons use `white-space:nowrap` with flexible padding; toolbar items collapse into the menu when space runs out.
3. Value cards: title clamps to 2 lines (`-webkit-line-clamp`) with the full text in the `title` attribute.
4. **Visual regression:** Playwright screenshots per locale (en/ru/es) at 375 px and 1280 px for Landing, Canvas, Goal editor, Report and Settings, compared in CI.

## 1.6 Implementation steps & estimates

| Step | Work | Est. |
|------|------|------|
| 1 | Write the EN wording (glossary + all strings) and get native-speaker review | 2 d |
| 2 | Add i18next with namespaces, lazy loading, detection, `<html lang>`; build the language selector | 1.5 d |
| 3 | Move every component string to `t()` keys (≈210 strings), including plurals and `_short` variants | 3 d |
| 4 | BE: `code` on all errors, validation details, `users.language`, `Accept-Language`; FE error mapping | 1.5 d |
| 5 | date-fns/day-picker/Intl locale wiring | 0.5 d |
| 6 | RU + ES translation of the catalogue (professional or native reviewer), plus curated quotes per locale | 3 d (+ reviewer time) |
| 7 | Report texts as insight codes (shared with plan 2) | 1 d |
| 8 | Pseudo-locale, key-parity tests, Playwright screenshots, layout fixes | 2 d |
| **Total** | | **≈ 14–15 dev-days** + translator review |

**Acceptance criteria:** no hard-coded user-visible strings (an ESLint rule `i18next/no-literal-string` in JSX, with an allow-list); all three locales have identical key sets; every screen passes the screenshot check in each locale at 375 px and 1280 px; switching language needs no reload and persists across sessions and devices.
