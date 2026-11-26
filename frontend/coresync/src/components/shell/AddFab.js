import { useLocation } from 'react-router-dom';
import Icon from '../common/Icon';
import { addTargetFor } from './navItems';
import styles from './Shell.module.css';

/** Mobile floating "+" on the Values and Goal screens (I-04.02). `onAdd(kind)` opens the matching editor. */
export default function AddFab({ onAdd }) {
  const { pathname } = useLocation();
  const target = addTargetFor(pathname);
  if (!target) return null;
  return (
    <button type="button" className={`${styles.fab} d-lg-none`} aria-label={target.label} title={target.label}
      onClick={() => onAdd(target.kind)}>
      <Icon name="plus" />
    </button>
  );
}
