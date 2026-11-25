/**
 * Props that make a non-button element (span, i) usable by keyboard and screen
 * readers: role, tab stop, Enter/Space activation and an accessible name (FE-16).
 */
export function clickable(onActivate, label) {
  const props = {
    role: 'button',
    tabIndex: 0,
    onClick: onActivate,
    onKeyDown: (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        onActivate(event);
      }
    },
  };
  if (label) props['aria-label'] = label;
  return props;
}
