# CoreSync glossary and tone guide (EN · RU · ES)

*Source: `plans/01-localization.md` §1.2 and §1.4. Task I-01.01.*

Use this before writing or translating any user-visible string: UI labels, help text, errors, emails, push texts and catalogue content. If a term isn't here, add it in the same PR that introduces it.

## 1. Core terms

One concept = one word, everywhere. The "Don't use" column lists the mixed terms found in today's UI.

| Concept | EN (use) | Don't use (EN) | RU | ES |
|---------|----------|----------------|----|----|
| Value | **Value** | core value | Ценность | Valor |
| Goal | **Goal** | objective | Цель | Meta |
| Child goal | **Sub-goal** | child goal, children goals | Подцель | Submeta |
| Action / reminder | **Action** (the reminder is a property of an action) | action item, action reminder, reminder (as a noun for the item) | Действие | Acción |
| Importance (1–5) | **Importance** | Weight | Важность | Importancia |
| Lowest target level | **Minimum** | min., minimum target, baseline | Минимум | Mínimo |
| Middle target level | **Target** | 100%, acceptable, "ideal or optimal" | Норма | Esperado |
| Highest target level | **Stretch** | max., maximum | Максимум | Máximo |
| Goal without a deadline | **Ongoing goal** | Lifetime goal | Бессрочная цель | Meta sin fecha límite |
| Goal reached | **Achieved** | done, completed (for goals) | Достигнута | Lograda |
| Report | **Report** / "My report" | My CoreSync Report, CoreSync Report | Отчёт / «Мой отчёт» | Informe / «Mi informe» |
| Verbs for auth | **Log in / Log out / Sign up** | Login, Logout, Signup (as verbs) | Войти / Выйти / Зарегистрироваться | Iniciar sesión / Cerrar sesión / Registrarse |
| Auth noun | **Login** (noun only, e.g. "Login page") | — | Вход | Inicio de sesión |
| Brand | **CoreSync** | CORESYNC (only in the logo artwork) | CoreSync | CoreSync |

> **Why "Meta" in Spanish:** *Objetivo* collides with the middle target level, and *Esperado* avoids that collision too. "Meta" sounds natural in both Spain and Latin America.

> **Gender agreement:** "la meta" and «цель» are feminine, so adjectives agree: *Lograda*, *Достигнута*.

### Short forms (tight slots: pills, toolbar, breadcrumb)

| Full | EN short | RU short | ES short |
|------|----------|----------|----------|
| Minimum / Target / Stretch | Min · Target · Stretch | Мин. · Норма · Макс. | Mín. · Esperado · Máx. |
| My CoreSync report | My report | Мой отчёт | Mi informe |

## 2. Related UI terms

These keep screens consistent with the core terms above.

| Concept | EN | RU | ES |
|---------|----|----|----|
| Today's due actions (header, bell) | Today's actions | Действия на сегодня | Acciones de hoy |
| Skip a reminder for today | Skip today | Пропустить сегодня | Saltar hoy |
| Pause an action / everything | Pause · Resume · Paused until … | Поставить на паузу · Возобновить · На паузе до … | Pausar · Reanudar · En pausa hasta … |
| Action without a goal | Everyday action | Повседневное действие | Acción del día a día |
| Goal with a unit and numbers | Count it in numbers | Считать в числах | Contarlo en números |
| Go on with an ended action | Renew | Продолжить | Renovar |
| Missed lately (Today) | Catch up | Наверстать | Ponte al día |
| Mark a goal achieved / not achieved | Mark as achieved / not achieved | Отметить как достигнутую / недостигнутую | Marcar como lograda / no lograda |
| Hide achieved goals | Hide achieved goals | Скрыть достигнутые цели | Ocultar metas logradas |
| Repeat (recurrence) | Repeat · Daily / Weekly / Every 2 weeks / Monthly / Yearly | Повторять · Ежедневно / Еженедельно / Раз в 2 недели / Ежемесячно / Ежегодно | Repetir · Diario / Semanal / Cada 2 semanas / Mensual / Anual |
| Reminder toggle | Notify me | Напоминать мне | Avisarme |
| Deadline | Set a deadline | Установить срок | Fijar fecha límite |
| Add menu (toolbar) | Add ▾ | Добавить ▾ | Añadir ▾ |
| Report status: aligned | Aligned | Сбалансировано | Equilibrado |
| Report status: under-invested | Needs attention | Требует внимания | Requiere atención |
| Report status: over-invested | Over-invested | Перекос усилий | Exceso de esfuerzo |
| Report status: no goals | No goals | Нет целей | Sin metas |
| Report section | Values overview | Обзор ценностей | Resumen de valores |
| Report section | Values without goals | Ценности без целей | Valores sin metas |
| Report section | Overdue goals | Просроченные цели | Metas vencidas |
| Report section | Goals without clear targets | Цели без чётких критериев | Metas sin criterios claros |
| Settings | Settings | Настройки | Ajustes |
| Log out everywhere | Log out on all devices | Выйти на всех устройствах | Cerrar sesión en todos los dispositivos |
| Email (noun) | email | эл. почта / адрес эл. почты | correo electrónico |
| Language selector | Language | Язык | Idioma |
| Language names (always in their own language) | English | Русский | Español |

## 3. Tone rules (all languages)

1. **Short and plain.** Everyday words; no jargon or "research-style" prose.
2. **Second person.** Talk to the user ("you"), not about them ("the user").
3. **One idea per sentence.** Split anything with "and also" or a comma splice.
4. **Verbs on buttons.** "Save", "Add goal", "Set targets"; never "OK" or "Submit" when a specific verb exists.
5. **Helper text is at most one sentence.** Longer explanations go behind a "?" tooltip or a "Learn more" link to the help center.
6. **Friendly, never guilt-tripping.** Insights suggest ("Consider adding a goal"), they don't scold.
7. **Consistent terms.** Only the words in §1 and §2. Don't invent synonyms for variety.
8. **No flags for languages.** Languages aren't countries. The selector shows language names in their own language: English · Русский · Español.
9. **Numbers, dates and plurals come from the i18n layer**, never from string concatenation ("1 цель, 2 цели, 5 целей").
10. **Brand:** always "CoreSync" in text.

### Russian

- Polite **«вы»**, lowercase (neutral standard for consumer apps).
- Use **«ё»** consistently (отчёт, ещё).
- Avoid anglicisms where a common word exists («цель», not «гол»).
- Expect +15–35 % length vs English; prefer the `_short` keys in tight slots.

### Spanish

- Informal **«tú»** (usual for consumer apps in Spain and Latin America).
- Neutral vocabulary: *correo electrónico* (not *email*/*mail*), *ajustes* (shorter than *configuración*).
- No *vosotros* forms, so the text works in Latin America too.
- Expect +15–30 % length vs English.

### Examples

| Don't | Do |
|-------|----|
| "Weight indicates the importance… minimum of 1(less important) and a maximum of 5(more important)." | "How important is this to you? 1 = a little, 5 = a lot." |
| "A deadline transforms a dream into a goal… Lifetime goals don't have a deadline." | "A deadline turns a wish into a plan. Leave it off for ongoing goals." |
| "No minimum target set for this goal!" | "No minimum yet" (+ "Add" link) |
| "Something went wrong, please try again." (for every error) | A specific message per error code, e.g. "We couldn't verify you're human. Please try again." |

## 4. Open decisions (for the native reviewers)

| # | Question | Options | Owner | Status |
|---|----------|---------|-------|--------|
| 1 | **Gender-neutral greeting in Spanish.** "Bienvenido a CoreSync" addresses the user as masculine. | (a) "Bienvenido a CoreSync" (common, short) · (b) **"Te damos la bienvenida a CoreSync"** (neutral, longer: check it fits the hero on mobile) | ES native reviewer | **Decided: (a) "Bienvenido a CoreSync"** (owner's choice); reviewer may still revisit |
| 2 | **Gendered adjectives addressing the user** in other ES/RU strings (e.g. "satisfecho" in "Lo mínimo que te dejaría satisfecho"). | Rephrase neutrally where possible, or keep the default masculine | ES and RU native reviewers | **Decided: rephrase neutrally where possible** (drafts follow this; reviewers check the rest) |

Record the decision here (and in the catalogue PR) when settled.

**Suggestion catalogue voice (I-03.20):** goal titles, targets and action summaries speak as the user in
the first person (EN "my/I", RU «я/мой» or impersonal, ES «mi/me»), never to them, because accepted ideas become the
user's own texts. Rules and examples: `content/suggestions/README.md`; enforced by `test_suggestion_content.py`.

## 5. Review status

The EN copy, all RU and ES catalogues (`frontend/coresync/src/locales/{ru,es}/`), the quotes and the suggestion catalogue (`content/suggestions`: values, goals, actions) were **reviewed and signed off by the owner**. New or changed strings need the same review before release. Spanish is neutral international (tú, no vosotros). Quote translations are the usual published ones where they exist, otherwise ours (sources: `content/quotes-sources.md`). Review in context with `npm start` and the language switcher; use `npm run i18n:export -- --lang ru` for a spreadsheet.
