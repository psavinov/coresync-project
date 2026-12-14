import { useId, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import { useHint } from './HintsProvider';
import { hintHelp } from './registry';
import { helpPath } from '../help/pages';
import styles from './Hint.module.css';

/** The callout itself, without the rules (also shown in the design gallery). */
export function HintCallout({ id, onDismiss, onTurnOff }) {
  const { t } = useTranslation('common');
  const titleId = useId();
  const help = hintHelp(id);
  return (
    // eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions
    <div role="note" aria-labelledby={titleId} className={styles.hint}
      onKeyDown={(event) => { if (event.key === 'Escape') { event.stopPropagation(); onDismiss(); } }}>
      <Icon name="sparkles" className={styles.icon} />
      <div className={styles.body}>
        <p id={titleId} className={styles.title}>{t(`hints.${id}.title`)}</p>
        <p className="mb-0">
          {t(`hints.${id}.body`)}
          {help && <> <a href={helpPath(help)} target="_blank" rel="noreferrer">{t('form.learn_more')}</a></>}
        </p>
        <div className={styles.actions}>
          <button type="button" className="btn btn-sm btn-secondary" onClick={onDismiss}>{t('hints.got_it')}</button>
          <button type="button" className="btn btn-sm btn-ghost" onClick={onTurnOff}>{t('hints.turn_off')}</button>
        </div>
      </div>
    </div>
  );
}

/**
 * A contextual tip (T2, DS-20) rendered in place, right after the thing it explains, so Tab reaches it after its
 * anchor. Never takes focus; Esc inside it = "Got it"; "Turn off tips" stops all of them.
 */
export default function Hint({ id, when = true, className = '' }) {
  const slot = useRef(null);
  const { visible, dismiss, turnOff } = useHint(id, when, slot);
  return (
    <div ref={slot} className={`${styles.slot} ${className}`.trim()} data-hint={id}>
      {visible && <HintCallout id={id} onDismiss={dismiss} onTurnOff={turnOff} />}
    </div>
  );
}
