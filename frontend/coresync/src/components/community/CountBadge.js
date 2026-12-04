/**
 * A small count pill (I-06.17/22): the visible number is hidden from screen readers, which hear `label` instead
 * ("3 unread messages"), so a link reads "Contacts, 3 unread messages" rather than "Contacts 3". Nothing at zero.
 */
export default function CountBadge({ count, label, className = '' }) {
  if (!count) return null;
  return (
    <span className={`d-inline-block rounded-pill bg-danger text-white fw-bold px-2 small lh-sm ${className}`}
      data-testid="count-badge">
      <span aria-hidden="true">{count > 99 ? '99+' : count}</span>
      <span className="visually-hidden">{label}</span>
    </span>
  );
}
