import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import Button from 'react-bootstrap/Button';
import Avatar from '../common/Avatar';
import UpgradePrompt from '../common/UpgradePrompt';
import { useToast } from '../feedback/FeedbackProvider';
import { useAuth } from '../../context/AuthContext';
import { dismissMatchAPICall, getMatchesAPICall } from '../../util/api/social.api';
import InviteDialog from './InviteDialog';
import { ReportDialog } from './ContactActions';
import { SafetyPanel } from './SafetyTips';
import EmptyState from '../common/EmptyState';

const DOT = ' · ';
// Not set up yet: the fix is the same for both (Settings › Social & privacy).
const SETUP_CODES = new Set(['MATCHING_CONSENT_MISSING', 'NOT_DISCOVERABLE']);

/**
 * Community › Discover (I-06.20, plans/06 §6.7): anonymous cards from `GET /social/matches` with "Why you match"
 * chips, Invite (preset picker, I-06.11), Not interested (30-day dismiss) and Report (B-075: also dismisses the card). Cards are an `<ul>` of `<article>`s,
 * each titled by its alias (h2), so screen readers can jump card to card by heading. When a card leaves the list,
 * focus moves to the next card (or the list heading), and a polite live region says what happened.
 */
export default function Discover() {
  const { t, i18n } = useTranslation(['common', 'settings', 'canvas']);
  const { profile } = useAuth();
  const toast = useToast();
  const [items, setItems] = useState([]);
  const [labels, setLabels] = useState({ values: {} });
  const [cursor, setCursor] = useState(null);
  const [state, setState] = useState('loading');   // loading | ready | denied | error
  const [denial, setDenial] = useState(null);
  const [loadingMore, setLoadingMore] = useState(false);
  const [inviting, setInviting] = useState(null);
  const [reporting, setReporting] = useState(null);
  const [announcement, setAnnouncement] = useState('');
  const listHeading = useRef(null);
  const cardRefs = useRef({});
  const languageNames = useMemo(() => {
    try { return new Intl.DisplayNames([i18n.language || 'en'], { type: 'language' }); } catch { return null; }
  }, [i18n.language]);

  const load = useCallback(async (next) => {
    try {
      const page = await getMatchesAPICall(profile.token, next);
      setItems((current) => (next ? [...current, ...page.items] : page.items));
      setLabels((current) => ({ values: { ...current.values, ...(page.labels?.values || {}) } }));
      setCursor(page.next_cursor || null);
      setState('ready');
    } catch (failure) {
      if (failure?.status === 403) {
        setDenial(failure);
        if (!next) setState('denied');
        else toast.error(failure);
      } else if (!next) {
        setState('error');
      } else {
        toast.error(failure);
      }
    }
  }, [profile.token, toast]);

  useEffect(() => { load(null); }, [load]);

  const remove = (card, message) => {
    const index = items.findIndex((item) => item.card_id === card.card_id);
    const rest = items.filter((item) => item.card_id !== card.card_id);
    setItems(rest);
    setAnnouncement(message);
    const next = rest[Math.min(index, rest.length - 1)];
    // After React commits: focus the card now in this position, else the list heading.
    setTimeout(() => (next ? cardRefs.current[next.card_id] : listHeading.current)?.focus(), 0);
  };

  const dismiss = async (card) => {
    try {
      await dismissMatchAPICall(profile.token, card.card_id);
      remove(card, t('community.discover.dismissed', { alias: card.alias }));
    } catch (failure) {
      toast.error(failure);
    }
  };

  const more = async () => {
    setLoadingMore(true);
    await load(cursor);
    setLoadingMore(false);
  };

  if (state === 'loading') return <p role="status" className="text-muted">{t('community.discover.loading')}</p>;
  if (state === 'error') {
    return (
      <div role="alert">
        <p>{t('community.discover.error')}</p>
        <Button variant="secondary" onClick={() => { setState('loading'); load(null); }}>{t('community.discover.retry')}</Button>
      </div>
    );
  }
  if (state === 'denied') return <Denied denial={denial} t={t} />;

  return (
    <section aria-labelledby="discover-title">
      <h2 className="h4" id="discover-title" tabIndex={-1} ref={listHeading}>{t('community.discover.title')}</h2>
      <p className="text-muted">{t('community.discover.intro')}</p>
      <SafetyPanel />
      <div className="visually-hidden" aria-live="polite" role="status">{announcement}</div>
      {items.length === 0 ? (
        <EmptyState illustration="community" data-testid="discover-empty">{t('community.discover.empty')}</EmptyState>
      ) : (
        <ul className="list-unstyled d-grid gap-3" style={{ gridTemplateColumns: 'repeat(auto-fill, minmax(17rem, 1fr))' }}>
          {items.map((card) => (
            <li key={card.card_id}>
              <MatchCard card={card} labels={labels} t={t} languageNames={languageNames}
                headingRef={(el) => { cardRefs.current[card.card_id] = el; }}
                onInvite={() => setInviting(card)} onDismiss={() => dismiss(card)} onReport={() => setReporting(card)} />
            </li>
          ))}
        </ul>
      )}
      {denial?.code === 'LIMIT_REACHED' && <UpgradePrompt error={denial.body} className="mt-3" />}
      {cursor && denial?.code !== 'LIMIT_REACHED' && (
        <Button variant="secondary" onClick={more} disabled={loadingMore}>{t('community.discover.more')}</Button>
      )}
      {inviting && (
        <InviteDialog card={inviting} onClose={() => setInviting(null)}
          onSent={() => { const card = inviting; setInviting(null); toast.success(t('community.invite.sent', { alias: card.alias }));
            remove(card, t('community.invite.sent', { alias: card.alias })); }}
          onGone={(message) => { const card = inviting; setInviting(null); toast.info(message); remove(card, message); }} />
      )}
      {reporting && (
        <ReportDialog targetRef={reporting.card_id} name={reporting.alias} context="card" onClose={() => setReporting(null)}
          // Not interested as well, so the card stays away even when the person isn't blocked.
          afterReport={() => dismissMatchAPICall(profile.token, reporting.card_id).catch((failure) => {
            if (failure?.status !== 404) throw failure;
          })}
          onDone={(message) => { const card = reporting; setReporting(null); remove(card, message); }} />
      )}
    </section>
  );
}

function Denied({ denial, t }) {
  if (denial?.code === 'LIMIT_REACHED') {
    return (
      <div>
        <p>{t('community.discover.limit')}</p>
        <UpgradePrompt error={denial.body} />
      </div>
    );
  }
  const reasons = denial?.body?.reasons || (denial?.code ? [{ code: denial.code, params: {} }] : []);
  const setup = reasons.length === 0 || reasons.some((r) => SETUP_CODES.has(r.code));
  return (
    <div data-testid="discover-denied">
      {setup ? <p>{t('community.discover.join_first')}</p> : (
        <>
          <p>{t('community.discover.not_yet')}</p>
          <ul>
            {reasons.map((r) => <li key={r.code}>{t(`settings:social_profile.reason.${r.code.toLowerCase()}`, r.params)}</li>)}
          </ul>
        </>
      )}
      <Link to="/settings/social" className="btn btn-primary">{t('community.discover.open_settings')}</Link>
    </div>
  );
}

export function MatchCard({ card, labels, t, languageNames, headingRef, onInvite, onDismiss, onReport }) {
  const titleId = `card-${card.card_id.slice(-12)}`;
  const chips = whyChips(card, labels, t);
  return (
    <article className="border rounded p-3 h-100 d-flex flex-column" aria-labelledby={titleId} data-testid="match-card">
      <div className="d-flex align-items-center gap-2 mb-2">
        <Avatar seed={`card-${card.alias}`} size={40} />
        <div>
          <h3 className="h6 mb-0" id={titleId} tabIndex={-1} ref={headingRef}>{card.alias}</h3>
          {card.why?.badge && <span className="small text-muted">{t(`community.discover.badge.${card.why.badge}`)}</span>}
        </div>
      </div>
      {chips.length > 0 && (
        <ul className="list-unstyled d-flex flex-wrap gap-1 mb-2" aria-label={t('community.discover.why')}>
          {chips.map((chip) => <li key={chip} className="rounded-pill border px-2 py-1 small">{chip}</li>)}
        </ul>
      )}
      <CardDetails card={card} t={t} languageNames={languageNames} />
      <div className="d-flex flex-wrap gap-2 mt-auto pt-2">
        <Button size="sm" onClick={onInvite} aria-label={t('community.discover.invite_label', { alias: card.alias })}>
          {t('community.discover.invite')}
        </Button>
        <Button size="sm" variant="ghost" onClick={onDismiss}
          aria-label={t('community.discover.dismiss_label', { alias: card.alias })}>
          {t('community.discover.dismiss')}
        </Button>
        {onReport && (
          <Button size="sm" variant="ghost-danger" onClick={onReport}
            aria-label={t('community.report.action_label', { name: card.alias })}>
            {t('community.report.action')}
          </Button>
        )}
      </div>
    </article>
  );
}

/** Life stage, languages, country · age bracket and bio of an anonymous card (whatever the person shows). */
export function CardDetails({ card, t, languageNames }) {
  return (
    <>
      {card.life_stage && <p className="mb-1 small">{t(`settings:social_profile.stage.${card.life_stage}`)}</p>}
      {(card.languages || []).length > 0 && (
        <p className="mb-1 small">
          <span className="visually-hidden">{t('community.discover.languages')} </span>
          {card.languages.map((code) => languageNames?.of(code) || code).join(', ')}
        </p>
      )}
      {(card.country || card.age_bracket) && <p className="mb-1 small">{[card.country, card.age_bracket].filter(Boolean).join(DOT)}</p>}
      {card.bio && <p className="mb-2 small fst-italic">{card.bio}</p>}
    </>
  );
}

/** "You both value Family, Health" · "Both working on Health" · "Both looking for: A mentor". */
export function whyChips(card, labels, t) {
  return (card.why?.parts || []).map((part) => {
    const keys = part.keys || [];
    if (part.kind === 'values') {
      return t('community.discover.why_values', { list: keys.map((k) => labels?.values?.[k] || k).join(', ') });
    }
    if (part.kind === 'goal_categories') {
      return t('community.discover.why_goal_categories', { list: keys.map((k) => t(`canvas:category.${k}`, k)).join(', ') });
    }
    if (part.kind === 'intents') {
      return t('community.discover.why_intents', { list: keys.map((k) => t(`settings:social_profile.intent.${k}`)).join(', ') });
    }
    return null;
  }).filter(Boolean);
}
