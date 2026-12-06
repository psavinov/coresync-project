import React from 'react';
import { useTranslation } from 'react-i18next';
import Icon from '../common/Icon';

/**
 * The transparency label every AI output carries (I-16.05, plans/16 §16.2, EU AI Act): "AI suggestion", with a
 * disclosure that says what data was used and that nothing changes until the user accepts the draft. Native
 * <details>, so it works with a keyboard and screen readers without extra script.
 */
export default function AiLabel({ className = '' }) {
  const { t } = useTranslation('common');
  return (
    <details className={`small text-body-secondary ${className}`} data-ai-label="">
      <summary>
        <Icon name="sparkles" className="me-1" />
        {t('ai.label')}
      </summary>
      <p className="mb-0 mt-1">{t('ai.label_help')}</p>
    </details>
  );
}
