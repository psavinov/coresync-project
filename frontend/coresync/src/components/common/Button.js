import BsButton from 'react-bootstrap/Button';
import Spinner from 'react-bootstrap/Spinner';

/**
 * The app's button (DS-10): react-bootstrap's Button with the design-system variants (primary · secondary · ghost ·
 * danger · ghost-danger · link; size sm / lg; add className="btn-icon" for icon-only, which needs an aria-label).
 *
 * Disabled rule: `disabled` when the action isn't available and needs no explanation. `loading` and `softDisabled`
 * use `aria-disabled` instead, so the button keeps focus (a keyboard user isn't thrown to the page top while saving)
 * and can carry a tooltip saying why; clicks are swallowed. `loading` also shows a spinner and sets `aria-busy`.
 */
export default function Button({ loading = false, softDisabled = false, onClick, children, ...rest }) {
  const blocked = loading || softDisabled;
  return (
    <BsButton {...rest} aria-busy={loading || undefined} aria-disabled={blocked || undefined}
      onClick={blocked ? (event) => event.preventDefault() : onClick}>
      {loading && <Spinner animation="border" size="sm" aria-hidden="true" />}
      {children}
    </BsButton>
  );
}
