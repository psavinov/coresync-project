import { useState, useEffect } from "react";
import Modal from 'react-bootstrap/Modal';
import Form from 'react-bootstrap/Form';
import Col from 'react-bootstrap/Col';
import Row from 'react-bootstrap/Row';
import Button from 'react-bootstrap/Button';
import { toApiDate, toDate, tomorrow } from "../util/dates";
import DateField from '../components/common/DateField';
import { useAuth } from "../context/AuthContext";
import EditorSurface from "../components/common/EditorSurface";
import FieldHelp from "../components/common/FieldHelp";
import { ErrorSummary, FieldError, useFieldErrors } from "../components/common/FormErrors";
import { useTranslation } from "react-i18next";
import LoadingOverlay from '../components/common/LoadingOverlay';
import DismissibleError from '../components/common/DismissibleError';
import GoalInspiration, { goalDraftFrom } from './GoalInspiration';
import GoalSharpen, { editedSinceDraft } from './GoalSharpen';
import { trackEvent } from '../analytics/client';
import { activeLanguage } from '../i18n';
import { sendSuggestionEvents } from '../util/api/suggestions.api';
import AppButton from '../components/common/Button';
import Hint from '../hints/Hint';
import { useHints } from '../hints/HintsProvider';
import MoreOptions from "../components/common/MoreOptions";
import Icon from '../components/common/Icon';
import { rangeFill } from '../util/rangeFill';
import MeasureFields from './MeasureFields';
import { readMeasure } from './goalMeasure';
import { LEVELS } from './ActionItem';

// DI-005: a new value or goal starts in the middle of the 1–5 scale (as onboarding does), not at "matters a little".
const DEFAULT_WEIGHT = 3;

/** DS-23: Target and Stretch appear on request (or when filled); Minimum is always there. */
function MoreLevels({ open, onOpen, children }) {
  const { t } = useTranslation('canvas');
  if (open) return children;
  return (
    <button type="button" className="btn btn-link px-0" onClick={onOpen}>
      <Icon name="plus" className="me-1" />{t('target.add_levels')}
    </button>
  );
}

/** A stored measure as the text of its fields; null when the goal isn't counted. */
const measureFields = (measure) => (measure
  ? { unit: measure.unit, ...Object.fromEntries(LEVELS.map((level) => [level, String(measure[level] ?? '')])) } : null);

function GoalEditor({value, selectedGoal, setOpen, currentGoals, addGoal, setSelectedGoal, updateGoal, parentGoalId, initialSection = 'details'}) {
  const { profile } = useAuth();

  const [loading, setLoading] = useState(false);
  const [weight, setWeight] = useState(selectedGoal?.weight || DEFAULT_WEIGHT);
  const [errorMessage, setErrorMessage] = useState("");
  const [serverErrors, setServerErrors] = useState({});
  // Field-level problems go next to the inputs; anything else goes to the alert at the top.
  const showSaveError = (error, fallback) => {
    if (error?.fields && Object.keys(error.fields).length) setServerErrors(error.fields);
    else setErrorMessage(error?.message || fallback);
  };
  const { t } = useTranslation('canvas');
  // DS-23 (F11): targets sit on the same form; opened "on targets" the levels show and Minimum gets focus.
  const onTargets = initialSection === 'measurements';
  const [levelsOpen, setLevelsOpen] = useState(onTargets);
  const [hasDeadline, setHasDeadline] = useState(!!selectedGoal?.deadline || false);
  // Kept as a Date; only formatted for display (FE-03: no parsing of locale strings).
  const [deadline, setDeadline] = useState(toDate(selectedGoal?.deadline));
  const [title, setTitle] = useState(selectedGoal?.title || "") ;
  const [min, setMin] = useState(selectedGoal?.min || "");
  const [max, setMax] = useState(selectedGoal?.max || "");
  const [mid, setMid] = useState(selectedGoal?.mid || "");
  const [counted, setCounted] = useState(() => measureFields(selectedGoal?.measure));   // I-04.33
  const read = counted ? readMeasure(counted) : { measure: null };
  // I-03.12: the suggestion the user started from; kept even if they reword it (plans/03 §3.6).
  const [templateId, setTemplateId] = useState(null);
  // I-16.06: the AI draft the user chose to use (fields as applied), so saving can report whether they edited it.
  const [aiDraft, setAiDraft] = useState(null);

  const applyAiDraft = (fields) => {
    setAiDraft(fields);
    setTitle(fields.title);
    setMin(fields.min);
    setMid(fields.mid);
    setMax(fields.max);
  };

  const applySuggestion = (suggestion) => {
    const draft = goalDraftFrom(suggestion);
    // I-16.11: an AI custom-value draft picked from "Need inspiration?" is accepted (or not) on Save, like I-16.06's.
    setAiDraft(suggestion.ai ? { title: draft.title, min: draft.min, mid: draft.mid, max: draft.max, useCase: suggestion.ai } : null);
    setTemplateId(draft.template_id);
    setTitle(draft.title);
    setMin(draft.min);
    setMid(draft.mid);
    setMax(draft.max);
    setWeight(draft.weight);
    setHasDeadline(!!draft.deadline);
    if (draft.deadline) setDeadline(draft.deadline);
  };

  const { done: hintDone } = useHints();
  const handleSave = () => {
    if (!validation.validate()) return;
    setLoading(true);
    if (min || mid || max) hintDone('goal.targets');   // DS-20: a goal saved with a level retires the tip

    const goalObject = {
      title: title.trim(),
      weight: parseInt(weight),
      value_id: value._id,
      min,
      mid,
      max,
      measure: read.measure,
      update_children: false
    };

    // The API only changes fields that are sent, so an explicit null clears the deadline.
    goalObject.deadline = hasDeadline
      ? toApiDate(deadline || tomorrow())
      : null;

    if (parentGoalId) {
      goalObject.parent_goal_id = parentGoalId;
    }
    if (templateId && !selectedGoal) {
      goalObject.template_id = templateId;
    }

    if (selectedGoal) {
      updateGoal(
        profile._id, selectedGoal._id, goalObject, profile.token,
        (response) => {
          setSelectedGoal(response);
          setLoading(false);
          setOpen(false);
        },
        (error) => {
          setLoading(false);
          showSaveError(error, t('goal.editor.update_failed'))
        }
      );
      return;
    }

    addGoal(
      profile._id, goalObject, profile.token,
      (response) => {
        if (aiDraft) {
          trackEvent('ai_draft_accepted', { use_case: aiDraft.useCase, edited: editedSinceDraft(aiDraft, goalObject) });
        }
        if (templateId) {
          sendSuggestionEvents(profile._id, profile.token,
            [{ kind: 'goal', event: 'accepted', template_id: templateId, lang: activeLanguage() }]);
        }
        setSelectedGoal(response);
        setLoading(false);
        setOpen(false);
      },
      (error) => {
        setLoading(false);
        showSaveError(error, t('goal.editor.create_failed'))
      }
    );
  };

  const [sameTitle, setSameTitle] = useState(false);

  useEffect(() => {
    // Same value only, case-insensitive, ignoring the goal being edited (FE-03).
    const normalized = title.trim().toLowerCase();
    if (normalized && currentGoals.find(goal => goal.value_id === value._id && goal._id !== selectedGoal?._id && goal.title.trim().toLowerCase() === normalized)) {
      setSameTitle(true);
    } else {
      setSameTitle(false);
    }
  }, [title, setSameTitle, currentGoals, selectedGoal, value._id]);

  // I-04.12: inline validation.
  const problems = sameTitle
    ? [{ field: 'customTitle', immediate: true, message: t('goal.editor.duplicate') }]
    : (!title.trim() ? [{ field: 'customTitle', message: t('goal.editor.title_required') }] : []);
  if (read.problem) problems.push({ field: read.field, message: t(`measure.problem.${read.problem}`) });
  useEffect(() => { setServerErrors({}); }, [title, weight]);
  // I-01.11: server VALIDATION_ERROR fields show next to their inputs (cleared when the user edits).
  if (serverErrors.title && !problems.length) problems.push({ field: 'customTitle', immediate: true, message: serverErrors.title });
  if (serverErrors.weight) problems.push({ field: 'goal-weight', immediate: true, message: serverErrors.weight });
  const validation = useFieldErrors(problems);




  return (
    <EditorSurface className="goal-modal" onClose={loading ? undefined : () => setOpen(false)} labelledBy="goal-editor-title">
      {loading && <LoadingOverlay />}
      <Modal.Header closeButton={!loading} onHide={() => setOpen(false)}>
        <Modal.Title as="h2" id="goal-editor-title" className="h4 text-truncate">{title || t('goal.editor.title_new')}</Modal.Title>
      </Modal.Header>
      <Modal.Body>
        <ErrorSummary problems={validation.summary} />
        {errorMessage && <DismissibleError message={errorMessage} onClose={() => setErrorMessage('')} />}
        <div className="d-flex justify-content-center">
          <Form className="w-90 " onSubmit={(event) => event.preventDefault()}>
               {!selectedGoal && value?._id && (
                 <GoalInspiration valueId={value._id} pickedId={templateId} onPick={applySuggestion} />
               )}
               <Row className="my-2">
                <Col className="text-justify">
                    <Form.Label htmlFor="customTitle">{t('goal.editor.field')}</Form.Label>
                    <Form.Control
                      type="text"
                      id="customTitle"
                      isInvalid={validation.invalid('customTitle')}
                      {...validation.fieldProps('customTitle', 'customTitleHelpBlock')}
                      placeholder={t('goal.editor.placeholder')}
                      value={title}
                      onChange={(event) => setTitle(event.target.value)}
                      data-autofocus={onTargets ? undefined : true}
                    />
                    <FieldError id={validation.errorId('customTitle')}>{validation.messageFor('customTitle')}</FieldError>
                    <FieldHelp id="customTitleHelpBlock" learnMore="goals">{t('goal.editor.help')}</FieldHelp>
                    {!selectedGoal && (
                      <GoalSharpen valueId={value?._id} title={title} onUse={applyAiDraft} onPickIdea={applySuggestion} />
                    )}
                </Col>
               </Row>
            <section aria-labelledby="goal-targets-title" className="mt-3">
              <h3 id="goal-targets-title" className="h6 mb-1">{t('goal.editor.tab_targets')}</h3>
              <Hint id="goal.targets" className="mt-2" />
                <Row className="my-3">
                  <Col className="text-justify">
                  <Form.Label htmlFor="min">{t('target.min')}</Form.Label>
                  <Form.Control
                      as="textarea"
                      rows={2}
                      id="min"
                      aria-describedby="minHelpBlock"
                      placeholder={t('target.min_placeholder')}
                      value={min}
                      onChange={(event) => setMin(event.target.value)}
                      style={{resize: "none"}}
                      data-autofocus={onTargets ? true : undefined}   // B-033: opened on Targets, the first target
                    />
                    <FieldHelp id="minHelpBlock" learnMore="targets">{t('target.min_help')}</FieldHelp>
                  </Col>
                </Row>
              <MoreLevels open={[levelsOpen, mid, max].some(Boolean)} onOpen={() => setLevelsOpen(true)}>
                <Row className="my-3">
                  <Col className="text-justify">
                    <Form.Label htmlFor="mid">{t('target.mid')}</Form.Label>
                    <Form.Control
                      as="textarea"
                      rows={2}
                      id="mid"
                      aria-describedby="midHelpBlock"
                      placeholder={t('target.mid_placeholder')}
                      value={mid}
                      onChange={(event) => setMid(event.target.value)}
                      style={{resize: "none"}}
                    />
                    <FieldHelp id="midHelpBlock" learnMore="targets">{t('target.mid_help')}</FieldHelp>
                  </Col>
                </Row>
                <Row className="my-3">
                  <Col className="text-justify" style={{paddingBottom: "2px"}}>
                    <Form.Label htmlFor="max">{t('target.max')}</Form.Label>
                    <Form.Control
                      as="textarea"
                      rows={2}
                      id="max"
                      aria-describedby="maxHelpBlock"
                      placeholder={t('target.max_placeholder')}
                      value={max}
                      onChange={(event) => setMax(event.target.value)}
                      style={{resize: "none"}}
                    />
                    <FieldHelp id="maxHelpBlock" learnMore="targets">{t('target.max_help')}</FieldHelp>
                  </Col>
                </Row>
              </MoreLevels>
              <MeasureFields value={counted} onChange={setCounted} validation={validation} />
            </section>
            <MoreOptions name="goal-editor" forceOpen={validation.invalid('goal-weight')}
              summary={t('goal.editor.more_summary', { weight })}>
               <Row className="my-2">
                  <Col className="text-justify">
                    <Form.Label htmlFor="goal-weight">{t('importance.label', { value: weight })}</Form.Label>
                    <Form.Range id="goal-weight" {...validation.fieldProps('goal-weight', 'weightHelpBlock')} min={1} max={5} step={1} value={weight} style={rangeFill(weight)} onChange={(event) => setWeight(event.target.value)}/>
                    <FieldError id={validation.errorId('goal-weight')}>{validation.messageFor('goal-weight')}</FieldError>
                    <FieldHelp id="weightHelpBlock">{t('importance.help')}</FieldHelp>
                  </Col>
                </Row>
                <Row className="my-2">
                  <Col className="text-justify">
                    <Form.Check // prettier-ignore
                      type="checkbox"
                      aria-describedby="dealinetHelpBlock"
                      id="custom-switch"
                      className="mt-3"
                      checked={hasDeadline}
                      label={t('goal.editor.deadline_toggle')}
                      onChange={(event) => setHasDeadline(event.target.checked)}
                    />
                    <FieldHelp id="dealinetHelpBlock" learnMore="goals">{t('goal.editor.deadline_help')}</FieldHelp>

                    {hasDeadline && (
                      <DateField id="goal-deadline" className="form-control mt-2" aria-label={t('goal.editor.deadline')}
                        value={deadline || tomorrow()} min={tomorrow()} onChange={(date) => setDeadline(date)} />
                    )}
                  </Col>
                </Row>
            </MoreOptions>
          </Form>
        </div>

      </Modal.Body>
      <Modal.Footer>
        <Button variant="ghost" onClick={() => setOpen(false)} disabled={loading}>{t('common:action.close')}</Button>
        <AppButton variant="primary" onClick={handleSave} loading={loading}>{t('common:action.save')}</AppButton>
      </Modal.Footer>
    </EditorSurface>
  );
}

export default GoalEditor;