import { useTranslation } from 'react-i18next';
import Avatar from '../common/Avatar';

const DOT = ' \u00b7 ';

/** The anonymous card others see, as the server rendered it (`POST /profile/preview`). */
export default function PreviewCard({ preview, languageNames, seed }) {
  const { t } = useTranslation(['settings', 'canvas']);   // canvas: focus-area names (B-034)
  const { card, alias, labels } = preview;
  const values = (card.top_values || []).map((key) => labels?.top_values?.[key] || key);
  return (
    <>
      <div className="d-flex align-items-center gap-2 mb-2">
        <Avatar seed={`card-${seed}`} size={36} />
        <strong>{alias}</strong>
      </div>
      {values.length > 0 && <p className="mb-1">{values.join(', ')}</p>}
      {(card.focus_areas || []).length > 0 && (
        <p className="mb-1 small">{card.focus_areas.map((c) => t(`canvas:category.${c}`, c)).join(DOT)}</p>
      )}
      {(card.intents || []).length > 0 && (
        <p className="mb-1 small">{card.intents.map((i) => t(`social_profile.intent.${i}`)).join(DOT)}</p>
      )}
      {card.life_stage && <p className="mb-1 small">{t(`social_profile.stage.${card.life_stage}`)}</p>}
      {(card.languages || []).length > 0 && (
        <p className="mb-1 small">{card.languages.map((code) => languageNames?.of(code) || code).join(', ')}</p>
      )}
      {(card.country || card.city_id) && (
        <p className="mb-1 small">{[labels?.city, card.country].filter(Boolean).join(', ')}</p>
      )}
      {preview.city_generalised && <p className="mb-1 small text-muted">{t('social_profile.city_generalised')}</p>}
      {card.age_bracket && <p className="mb-1 small">{card.age_bracket}</p>}
      {card.bio && <p className="mb-0 small fst-italic">{card.bio}</p>}
    </>
  );
}
