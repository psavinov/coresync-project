import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../components/feedback/FeedbackProvider';
import { FLAGS, useFlag } from '../context/useFlag';
import AiResult from '../components/ai/AiResult';
import Chip from '../components/common/Chip';
import { quickAddAPICall } from '../util/api/ai.api';
import { trackEvent } from '../analytics/client';
import ActionEditor from './ActionEditor';
import { repeatParts } from './repeatRules';

const TEXT_MAX = 200;
const SEP = ' · ';
const VALUE = 'value:';

/** What the draft suggests it's for: a goal, a value (as an everyday action), or nothing yet. */
const suggestedFor = (output) => output.goal_id || (output.value_id ? VALUE + output.value_id : '');

/** The parts of the draft that were understood, as short phrases ("Weekly · Tue, Thu", "19:00", "from 23/12"). */
function understood(output, t) {
  const parts = [];
  if (output.repeat_rule) {
    parts.push(...repeatParts(t, output));
  } else if (output.weekdays?.length || output.start) {
    parts.push(t('quick_add.once'));
  }
  if (output.time) parts.push(output.time);
  if (output.start) parts.push(t('quick_add.from', { date: output.start.split('-').reverse().slice(0, 2).join('/') }));
  return parts;
}

/**
 * Quick add (I-16.16): one sentence → an action draft ("Run 5 km every Monday at 7am"). The server parses it with
 * grammars (no model, no AI consent, no quota) and suggests a goal, or a value when no goal fits; the user confirms it and reviews the draft
 * in the action editor, where every filled-in field says "Suggested" until changed. Nothing is created before Save.
 */
export default function QuickAdd({ values = [], goals = [], addAction, onAdded }) {
  const { t } = useTranslation('canvas');
  const { profile } = useAuth();
  const toast = useToast();
  const on = useFlag(FLAGS.AI_COACHING, true) !== false;
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState(null);
  const [support, setSupport] = useState(null);
  const [target, setTarget] = useState('');            // a goal's id, or VALUE + a value's id: no goal (I-04.32)
  const [editing, setEditing] = useState(false);
  const open = useMemo(() => goals.filter((goal) => !goal.achieved), [goals]);
  if (!on || !addAction || !values.length) return null;

  const choices = draft?.goal_choices || [];
  const ordered = [...open].sort((a, b) => (choices.includes(b._id) - choices.includes(a._id)));
  const goal = open.find((item) => item._id === target);
  const value = values.find((item) => (goal ? item._id === goal.value_id : VALUE + item._id === target));
  const suggestedTarget = draft && suggestedFor(draft);

  const reset = () => { setDraft(null); setSupport(null); setTarget(''); setEditing(false); };
  const submit = (event) => {
    event.preventDefault();
    if (!text.trim() || busy) return;
    setBusy(true);
    reset();
    quickAddAPICall(profile._id, text.trim(), profile.token, (data) => {
      setBusy(false);
      if (data?.kind === 'resources') { setSupport(data); return; }
      setDraft(data.output);
      setTarget(suggestedFor(data.output));
    }, (error) => { setBusy(false); toast.error(error, t('quick_add.failed')); });
  };
  const saved = ({ actions, edited }) => {
    trackEvent('quick_add_saved', { actions, edited: edited || target !== suggestedTarget });
    toast.success(t('quick_add.saved', { count: actions }));
    setText('');
    reset();
    onAdded?.();
  };

  return (
    <section aria-labelledby="quick-add-title" className="mb-3">
      <h2 id="quick-add-title" className="h6">{t('quick_add.title')}</h2>
      <Form onSubmit={submit} className="d-flex gap-2">
        <Form.Label htmlFor="quick-add-text" visuallyHidden>{t('quick_add.label')}</Form.Label>
        <Form.Control id="quick-add-text" value={text} maxLength={TEXT_MAX} placeholder={t('quick_add.placeholder')}
          onChange={(event) => setText(event.target.value)} aria-describedby="quick-add-help" />
        <Button type="submit" variant="secondary" disabled={busy || !text.trim()}>{t('quick_add.submit')}</Button>
      </Form>
      <Form.Text id="quick-add-help">{t('quick_add.help')}</Form.Text>

      {support && <AiResult className="mt-2" result={support} />}

      {draft && !editing && (
        <div className="border rounded p-3 mt-2" role="group" aria-label={t('quick_add.draft_label')}>
          <p className="mb-1"><strong>{draft.summary || text}</strong> <Chip className="small">{t('action.editor.suggested')}</Chip></p>
          {understood(draft, t).length > 0 && <p className="small text-body-secondary mb-2">{understood(draft, t).join(SEP)}</p>}
          <Form.Label htmlFor="quick-add-goal" className="small mb-1">
            {t('quick_add.goal')}{suggestedTarget && target === suggestedTarget && <Chip className="ms-2 small">{t('action.editor.suggested')}</Chip>}
          </Form.Label>
          <Form.Select id="quick-add-goal" value={target} onChange={(event) => setTarget(event.target.value)}>
            <option value="">{t('quick_add.choose_goal')}</option>
            {ordered.length > 0 && (
              <optgroup label={t('quick_add.goals')}>
                {ordered.map((item) => <option key={item._id} value={item._id}>{item.title}</option>)}
              </optgroup>
            )}
            <optgroup label={t('quick_add.no_goal')}>
              {values.map((item) => <option key={item._id} value={VALUE + item._id}>{item.title}</option>)}
            </optgroup>
          </Form.Select>
          <div className="d-flex gap-2 mt-2">
            <Button size="sm" variant="primary" disabled={!value} onClick={() => setEditing(true)}>{t('quick_add.review')}</Button>
            <Button size="sm" variant="ghost" onClick={reset}>{t('quick_add.cancel')}</Button>
          </div>
        </div>
      )}

      {editing && value && (
        <ActionEditor value={value} goal={goal} type={draft.type || 'min'} draft={draft} addAction={addAction}
          setOpen={(isOpen) => { if (!isOpen) setEditing(false); }} onSaved={saved} />
      )}
    </section>
  );
}
