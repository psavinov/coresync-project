# 09 · Map

`/app/map` — a zoomable map of values and goals (desktop only).

### MAP-001 · Open the map
- User: Free (account has data)
- Steps: 1. Click "Map" in the navigation (or on the Values page).
- Expected: A map with each value and its goals as connected items; the hint "Drag to move · Ctrl or ⌘ + wheel to
  zoom · Tab moves between items".

### MAP-002 · Zoom
- User: Free
- Steps: 1. Click "Zoom in" twice, "Zoom out" once, then "Reset".
- Expected: The map zooms each time; "Reset" returns to the start view.

### MAP-003 · Drag to move
- User: Free
- Steps: 1. Drag the empty area of the map.
- Expected: The view moves with the pointer.

### MAP-004 · Keyboard
- User: Free
- Steps: 1. Press Tab inside the map. 2. Press Enter on a goal.
- Expected: Focus moves item by item ("Value: …", "Goal: …"); Enter opens the goal page.

### MAP-005 · Close the map
- User: Free
- Steps: 1. Click "Close map" (or press Esc).
- Expected: You return to the Values page.

### MAP-006 · Empty map
- User: a new account with no values
- Steps: 1. Open `/app/map`.
- Expected: "Nothing to map yet." with an "Open your values" link.

### MAP-007 · Small screen
- User: Free in a 390 px wide window
- Steps: 1. Open `/app/map`.
- Expected: "The map needs a wider screen." with a link back to values.
