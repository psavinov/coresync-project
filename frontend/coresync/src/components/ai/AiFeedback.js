import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { trackEvent } from '../../analytics/client';
import Icon from '../common/Icon';

export const AI_USE_CASES = ['goal_sharpening', 'custom_value_ideas', 'report_explanation', 'weekly_summary', 'reschedule', 'slip_risk', 'reflection_prompt'];

/**
 * Thumbs up / down under an AI draft (I-16.11): one `ai_draft_rated` event per choice (use case + rating only, never
 * the text). Changing your mind sends the new rating; pressing the same one again does nothing.
 */
export default function AiFeedback({ useCase }) {
  const { t } = useTranslation('common');
  const [rating, setRating] = useState(null);
  if (!AI_USE_CASES.includes(useCase)) return null;
  const rate = (value) => {
    if (value === rating) return;
    setRating(value);
    trackEvent('ai_draft_rated', { use_case: useCase, rating: value });
  };
  return (
    <div className="d-flex align-items-center gap-1 small text-body-secondary mt-2" role="group" aria-label={t('ai.feedback')}>
      <span>{t('ai.feedback')}</span>
      <button type="button" className="btn btn-sm btn-ghost btn-icon" aria-pressed={rating === 'up'} onClick={() => rate('up')}>
        <Icon name="smile" label={t('ai.helpful')} />
      </button>
      <button type="button" className="btn btn-sm btn-ghost btn-icon" aria-pressed={rating === 'down'} onClick={() => rate('down')}>
        <Icon name="frown" label={t('ai.not_helpful')} />
      </button>
      {rating && <span role="status">{t('ai.thanks')}</span>}
    </div>
  );
}
