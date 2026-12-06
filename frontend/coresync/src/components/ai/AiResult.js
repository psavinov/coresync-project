import React from 'react';
import { useTranslation } from 'react-i18next';
import AiFeedback from './AiFeedback';
import AiLabel from './AiLabel';

/**
 * Frame for one AI answer (I-16.05). `result` is the API's `{kind, label, output}`:
 *
 * * `kind: "draft"`     → the AI label, then `children` (the draft itself), then thumbs up/down (I-16.11);
 * * `kind: "resources"` → a calm card with the localized message and helplines (I-16.03), never an error and
 *   never the draft UI.
 */
export default function AiResult({ result, children, className = '' }) {
  const { t } = useTranslation('common');
  if (!result) return null;
  if (result.kind === 'resources') {
    const { message, resources = [] } = result.output || {};
    return (
      <section className={`border rounded p-3 ${className}`} aria-label={t('ai.resources_title')}>
        <p className="mb-2">{message}</p>
        {resources.length > 0 && (
          <ul className="mb-0">
            {resources.map((item) => (
              <li key={`${item.name}-${item.contact}`}>
                {item.name}: {/^https?:\/\//.test(item.contact)
                  ? <a href={item.contact} target="_blank" rel="noreferrer">{item.contact}</a>
                  : <a href={`tel:${item.contact.replace(/[^\d+]/g, '')}`}>{item.contact}</a>}
              </li>
            ))}
          </ul>
        )}
      </section>
    );
  }
  return (
    <div className={className}>
      <AiLabel className="mb-2" />
      {children}
      <AiFeedback useCase={result.use_case} />
    </div>
  );
}
