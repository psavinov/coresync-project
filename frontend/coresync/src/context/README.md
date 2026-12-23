# Shared state

React contexts and hooks that many screens use.

| File | Gives you |
|------|-----------|
| [`AuthContext.js`](AuthContext.js) | The signed-in user, login and logout. The access token stays in memory only |
| [`CanvasContext.js`](CanvasContext.js) | Values, goals, actions and the functions that change them |
| [`NotificationsContext.js`](NotificationsContext.js) | The inbox and the live connection |
| [`ScrollContext.js`](ScrollContext.js) | Scrolling to a section |
| [`useEntitlement.js`](useEntitlement.js) | Whether the user's plan includes a feature, or its limit |
| [`useFlag.js`](useFlag.js) | A feature flag |
| [`useSocialBadge.js`](useSocialBadge.js) | Waiting invites and unread messages |
