# Frontend helpers

| Topic | Files |
|-------|-------|
| Server | [`api/`](api/README.md), [`sse.js`](sse.js) (live connection), [`errorReporter.js`](errorReporter.js), [`webVitals.js`](webVitals.js) |
| Offline and updates | [`offlineQueue.js`](offlineQueue.js), [`serviceWorker.js`](serviceWorker.js), [`useOnline.js`](useOnline.js), [`staleBuild.js`](staleBuild.js) |
| Dates, numbers, colours | [`dates.js`](dates.js), [`numbers.js`](numbers.js), [`colorUtil.js`](colorUtil.js) |
| Accessibility and motion | [`a11y.js`](a11y.js), [`motion.js`](motion.js) |
| Sign-in | [`passwordStrength.js`](passwordStrength.js), [`webauthn.js`](webauthn.js), [`betaInvite.js`](betaInvite.js) |
| Browser notifications | [`push.js`](push.js) |
| Screen and forms | [`screenUtil.js`](screenUtil.js), [`ScrollHandler.js`](ScrollHandler.js), [`rangeFill.js`](rangeFill.js) |

Always format dates and numbers with these helpers: they follow the user's language.
