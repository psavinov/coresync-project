# Routes

One component per address, plus the guards around them. The route table is in [`frontend/coresync/src/App.js`](../App.js).

| File | Address or role |
|------|-----------------|
| [`Landing.js`](Landing.js) | `/` |
| [`CanvasRoute.js`](CanvasRoute.js) | The planning screens |
| [`Help.js`](Help.js), [`WhatsNew.js`](WhatsNew.js), [`Accessibility.js`](Accessibility.js), [`Legal.js`](Legal.js) | Public pages |
| [`AdminKpis.js`](AdminKpis.js) | Key figures for staff |
| [`NotFound.js`](NotFound.js) | Unknown address |
| [`RequireAuth.js`](RequireAuth.js) | Sends signed-out visitors to the login |
| [`LoginLink.js`](LoginLink.js) | Links in emails that open the login |
| [`routeTitles.js`](routeTitles.js) | The page title of every route |

A new route needs a title in `routeTitles.js`: screen readers announce it.
