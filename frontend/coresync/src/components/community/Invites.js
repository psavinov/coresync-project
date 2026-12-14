import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Avatar from '../common/Avatar';
import UpgradePrompt from '../common/UpgradePrompt';
import { useConfirm, useToast } from '../feedback/FeedbackProvider';
import { useAuth } from '../../context/AuthContext';
import { refreshSocialBadge } from '../../context/useSocialBadge';
import { blockPersonAPICall, getInvitesAPICall, respondInviteAPICall } from '../../util/api/social.api';
import { CardDetails } from './Discover';
import { ReportDialog } from './ContactActions';
import EmptyState from '../common/EmptyState';
import { Link } from 'react-router-dom';

export const BOXES = ['received', 'sent'];

/**
 * Community › Invites (I-06.21, plans/06 §6.7): Received / Sent tabs (WAI-ARIA tabs, arrow keys move between them).
 * Received: the sender's anonymous card, their message, Accept / Decline / Block / Report (B-075: reporting also declines). Sent: the alias you invited and
 * "No response yet" / "Expired" / "Accepted" (then the revealed name and handle), with Withdraw while waiting.
 * Every action updates the list in place (no reload) and is announced in a polite live region.
 */
export default function Invites() {
  const { t, i18n } = useTranslation(['common', 'settings', 'canvas']);
  const [box, setBox] = useState('received');
  const [lists, setLists] = useState({ received: null, sent: null });
  const [failed, setFailed] = useState(false);
  const [announcement, setAnnouncement] = useState('');
  const { profile } = useAuth();
  const tabs = useRef({});
  const languageNames = useMemo(() => {
    try { return new Intl.DisplayNames([i18n.language || 'en'], { type: 'language' }); } catch { return null; }
  }, [i18n.language]);

  const load = useCallback((which) => {
    setFailed(false);
    getInvitesAPICall(profile.token, which)
      .then((data) => setLists((current) => ({ ...current, [which]: data.items || [] })))
      .catch(() => setFailed(true));
  }, [profile.token]);

  useEffect(() => { load(box); }, [box, load]);

  const update = (which, id, change, message) => {
    setLists((current) => ({ ...current, [which]: change(current[which] || [], id) }));
    if (message) setAnnouncement(message);
    refreshSocialBadge();
  };

  const onKeyDown = (event) => {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const index = BOXES.indexOf(box);
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? BOXES.length - 1
      : (index + (event.key === 'ArrowRight' ? 1 : -1) + BOXES.length) % BOXES.length;
    setBox(BOXES[next]);
    tabs.current[BOXES[next]]?.focus();
  };

  const items = lists[box];
  return (
    <section aria-labelledby="invites-title">
      <h2 className="h4" id="invites-title">{t('community.invites.title')}</h2>
      <div role="tablist" aria-label={t('community.invites.title')} className="nav nav-tabs mb-3">
        {BOXES.map((name) => (
          <button key={name} type="button" role="tab" id={`invites-tab-${name}`} aria-controls={`invites-panel-${name}`}
            aria-selected={box === name} tabIndex={box === name ? 0 : -1} ref={(el) => { tabs.current[name] = el; }}
            className={`nav-link ${box === name ? 'active' : ''}`} onClick={() => setBox(name)} onKeyDown={onKeyDown}>
            {t(`community.invites.${name}`)}
          </button>
        ))}
      </div>
      <div className="visually-hidden" aria-live="polite" role="status">{announcement}</div>
      <div role="tabpanel" id={`invites-panel-${box}`} aria-labelledby={`invites-tab-${box}`}>
        {failed && (
          <div role="alert">
            <p>{t('community.invites.error')}</p>
            <Button variant="secondary" onClick={() => load(box)}>{t('community.discover.retry')}</Button>
          </div>
        )}
        {!failed && items === null && <p role="status" className="text-muted">{t('community.invites.loading')}</p>}
        {!failed && items?.length === 0 && (
          <EmptyState illustration="community" data-testid="invites-empty"
            action={<Link className="btn btn-secondary" to="/app/community">{t('community.section.discover')}</Link>}>
            {t(`community.invites.empty_${box}`)}
          </EmptyState>
        )}
        {!failed && items?.length > 0 && (
          <ul className="list-unstyled d-grid gap-3">
            {items.map((item) => (
              <li key={item.id}>
                {box === 'received'
                  ? <ReceivedInvite item={item} t={t} languageNames={languageNames} onDone={(change, msg) => update('received', item.id, change, msg)} />
                  : <SentInvite item={item} t={t} onDone={(change, msg) => update('sent', item.id, change, msg)} />}
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  );
}

const without = (list, id) => list.filter((item) => item.id !== id);

function InviteMessage({ item, t }) {
  return (
    <>
      {item.preset_id && <p className="mb-1">{t(`community.invite_presets.${item.preset_id}`)}</p>}
      {item.message && <blockquote className="mb-1 border-start ps-2 fst-italic">{item.message}</blockquote>}
    </>
  );
}

function ReceivedInvite({ item, t, languageNames, onDone }) {
  const { profile } = useAuth();
  const toast = useToast();
  const confirm = useConfirm();
  const [busy, setBusy] = useState(false);
  const [limit, setLimit] = useState(null);
  const [reporting, setReporting] = useState(false);
  const card = item.from;
  const titleId = `invite-${item.id}`;

  const run = async (work) => {
    setBusy(true);
    try { await work(); } catch (failure) {
      if (failure?.code === 'LIMIT_REACHED') setLimit(failure.body);
      else if (failure?.status === 404) onDone(without, t('community.invites.gone'));
      else toast.error(failure);
    } finally { setBusy(false); }
  };
  const accept = () => run(async () => {
    const out = await respondInviteAPICall(profile.token, item.id, 'accept');
    const message = t('community.invites.accepted', { name: out.person?.display_name || out.person?.handle, handle: out.person?.handle });
    toast.success(message);
    onDone(without, message);
  });
  const decline = () => run(async () => {
    await respondInviteAPICall(profile.token, item.id, 'decline');
    onDone(without, t('community.invites.declined', { alias: card.alias }));
  });
  const block = () => run(async () => {
    const ok = await confirm({ title: t('community.invites.block_title', { alias: card.alias }),
      message: t('community.invites.block_confirm'), confirmLabel: t('community.invites.block'), danger: true });
    if (!ok) return;
    await blockPersonAPICall(profile.token, card.card_id);
    onDone(without, t('community.invites.blocked', { alias: card.alias }));
  });

  return (
    <article className="border rounded p-3" aria-labelledby={titleId} data-testid="received-invite">
      <div className="d-flex align-items-center gap-2 mb-2">
        <Avatar seed={`card-${card.alias}`} size={40} />
        <h3 className="h6 mb-0" id={titleId}>{card.alias}</h3>
      </div>
      <InviteMessage item={item} t={t} />
      <CardDetails card={card} t={t} languageNames={languageNames} />
      {limit && <UpgradePrompt error={limit} className="my-2" />}
      <div className="d-flex flex-wrap gap-2 pt-2">
        <Button size="sm" onClick={accept} disabled={busy} aria-label={t('community.invites.accept_label', { alias: card.alias })}>
          {t('community.invites.accept')}
        </Button>
        <Button size="sm" variant="ghost" onClick={decline} disabled={busy}
          aria-label={t('community.invites.decline_label', { alias: card.alias })}>{t('community.invites.decline')}</Button>
        <Button size="sm" variant="ghost-danger" onClick={block} disabled={busy}
          aria-label={t('community.invites.block_label', { alias: card.alias })}>{t('community.invites.block')}</Button>
        <Button size="sm" variant="ghost-danger" onClick={() => setReporting(true)} disabled={busy}
          aria-label={t('community.report.action_label', { name: card.alias })}>{t('community.report.action')}</Button>
      </div>
      {reporting && (
        <ReportDialog targetRef={card.card_id} name={card.alias} context="invite" refId={item.id}
          onClose={() => setReporting(false)}
          // A reported invite is declined (silently, as ever): it leaves the box whether or not the person is blocked.
          afterReport={() => respondInviteAPICall(profile.token, item.id, 'decline').catch((failure) => {
            if (failure?.status !== 404) throw failure;
          })}
          onDone={(message) => { setReporting(false); onDone(without, message); }} />
      )}
    </article>
  );
}

function SentInvite({ item, t, onDone }) {
  const { profile } = useAuth();
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const person = item.to?.person;
  const titleId = `sent-${item.id}`;
  const withdraw = async () => {
    setBusy(true);
    try {
      await respondInviteAPICall(profile.token, item.id, 'withdraw');
      onDone(without, t('community.invites.withdrawn', { alias: item.to.alias }));
    } catch (failure) {
      if (failure?.status === 404) onDone(without, '');
      else toast.error(failure);
    } finally { setBusy(false); }
  };
  return (
    <article className="border rounded p-3" aria-labelledby={titleId} data-testid="sent-invite">
      <h3 className="h6 mb-1" id={titleId}>{item.to?.alias}</h3>
      <p className="small mb-1" data-testid="sent-status">
        {item.status === 'accepted' && person
          ? t('community.invites.status_accepted_person', { name: person.display_name || person.handle, handle: person.handle })
          : t(`community.invites.status_${item.status}`)}
      </p>
      <InviteMessage item={item} t={t} />
      {item.status === 'no_response' && (
        <Button size="sm" variant="ghost" className="mt-2" onClick={withdraw} disabled={busy}
          aria-label={t('community.invites.withdraw_label', { alias: item.to.alias })}>{t('community.invites.withdraw')}</Button>
      )}
    </article>
  );
}
