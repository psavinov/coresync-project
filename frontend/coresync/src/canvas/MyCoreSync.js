import { useCanvas } from "../context/CanvasContext";
import { useEffect, useState, useMemo, useCallback, memo } from 'react';
import { useAuth } from "../context/AuthContext";
import ValuesGrid from "./ValuesGrid";
import GoalTree from "./GoalTree";
import GoalDetail from "./GoalDetail";
import TodayView from "./TodayView";
import ValueEditor from "./ValueEditor";
import GoalEditor from "./GoalEditor";
import ReportPage from "../report/ReportPage";
import ReportHistory from "../report/ReportHistory";
import SnapshotPage from "../report/SnapshotPage";
import RecapPage from "../report/Recap";
import { ComparePage } from "../report/Compare";
import ReviewPage from "../report/ReviewPage";
import MapView from "./MapView";
import OnboardingWizard, { needsOnboarding } from "./OnboardingWizard";
import { useNavigate } from 'react-router-dom';
import Alert from 'react-bootstrap/Alert';
import Icon from '../components/common/Icon';
import Skeleton from '../components/common/Skeleton';
import EmptyState from '../components/common/EmptyState';
import ShellBanners from '../components/shell/ShellBanners';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import styles from './canvas.module.css';


/**
 * The catalogue entry a value came from (I-03.07): by `template_key`, so a renamed value keeps its description;
 * values created before the key existed fall back to matching the title. Custom values have none.
 */
export function catalogueEntryFor(value, catalogue) {
  if (value.template_key) return catalogue.find((entry) => (entry.template_key || entry._id) === value.template_key) || '';
  if (value.custom) return '';
  return catalogue.find((entry) => entry.title === value.title) || '';
}

/**
 * The app's pages under CanvasRoute (I-04.01): Today, the values grid, a value's goal tree, a goal's detail page and
 * the report page (I-02.09), chosen by the route. It loads values, goals and actions once per user and opens the editor
 * the floating "+" asks for (`addRequest`: a value, a goal of the open value, or a sub-goal of the open goal).
 */
const MyCoreSync = memo(function MyCoreSync({
  routeValueId, routeGoalId, reportOpen, reportHistory = false, reportCompare = false, reportSnapshotId = null, reportRecapId = null, review = false, map = false, addRequest, onAddHandled, grid = false, tree = false, today = false, onAdd,
  welcome = false,
}) {
  const { profile } = useAuth();
  const { t } = useTranslation('canvas');

  const {
    values, goals, actions, loaded,
    getValues, addValue, updateValue, deleteValue, reorderValues,
    getGoals, addGoal, updateGoal, deleteGoal, reorderGoals,
    getActions, addAction, addActions, updateAction, renewAction, pauseAction, resumeAction, deleteAction
  } = useCanvas();

  const routeGoal = routeGoalId ? goals.find((goal) => goal._id === routeGoalId) : null;
  const routedValueId = routeValueId || routeGoal?.value_id || null;
  const selectedValue = routedValueId ? values.find((value) => value._id === routedValueId) || null : null;
  const [loadError, setLoadError] = useState("");
  // { kind: 'value' | 'goal' | 'child' } from the floating "+".
  const [adding, setAdding] = useState(null);

  // Load once per user; token refreshes don't need a reload (FE-07: failures are shown).
  const userId = profile?._id;
  const token = profile?.token;
  useEffect(() => {
    if (!userId || !token) return;
    const onError = (error) => setLoadError(error?.message || t('load_failed'));
    getValues(userId, token, () => {}, onError);
    getGoals(userId, token, () => {}, onError);
    getActions(userId, token, () => {}, onError);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [getValues, getGoals, getActions, userId]);

  // Only a new request opens an editor; without an open value it falls back to adding a value. The request is
  // consumed at once (B-042): a remount (e.g. /settings → /settings/profile) must not replay an old "+" tap.
  useEffect(() => {
    if (!addRequest) return;
    const kind = addRequest.kind === 'child' && !routeGoal ? 'goal' : addRequest.kind;
    setAdding({ kind: selectedValue ? kind : 'value' });
    onAddHandled?.();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [addRequest]);

  // I-04.17: a first login (no values, wizard never seen) or an unfinished wizard opens /app/welcome instead of Today.
  const navigate = useNavigate();
  const startWizard = today && needsOnboarding(profile, values, loaded.values);
  useEffect(() => { if (startWizard) navigate('/app/welcome', { replace: true }); }, [startWizard, navigate]);

  const reloadGoals = useCallback(() => getGoals(userId, token, () => {}, () => {}), [getGoals, userId, token]);
  const closeAdding = useCallback((open) => { if (!open) setAdding(null); }, []);

  const filteredGoals = useMemo(() => {
    return selectedValue ? goals.filter((goal) => goal.value_id === selectedValue._id) : [];
  }, [goals, selectedValue]);

  const filteredActions = useMemo(() => {
    return selectedValue ? actions.filter((action) => action.value_id === selectedValue._id) : [];
  }, [actions, selectedValue]);

  return (
    <section id="canvas" className={styles.canvas}>
      <div className={styles.canvasContainer}>   {/* visible at once: it is the page (I-04.26) */}
        <ShellBanners survey={!review} />
        {loadError && (
          <Alert variant="danger" className="m-3" onClose={() => setLoadError("")} dismissible>
            <Icon name="frown" className="me-2" />{loadError}
          </Alert>
        )}

        {/* I-04.16: the shape of the page while the first load runs, never a misleading empty state */}
        {grid && !loaded.values && <Skeleton kind="grid" label={t('common:app.loading')} />}
        {today && !(loaded.values && loaded.goals) && <Skeleton kind="list" label={t('common:app.loading')} />}
        {tree && !selectedValue && !(loaded.values && loaded.goals) && <Skeleton kind="list" label={t('common:app.loading')} />}
        {routeGoalId && !tree && !routeGoal && !loaded.goals && <Skeleton kind="detail" label={t('common:app.loading')} />}

        {!routedValueId && grid && loaded.values && (
          <ValuesGrid values={values} goals={goals} updateValue={updateValue} deleteValue={deleteValue} reorderValues={reorderValues}
            onAddValue={() => onAdd && onAdd('value')} />
        )}

        {welcome && (
          <OnboardingWizard values={values} goals={goals} loaded={loaded.values && loaded.goals}
            addValue={addValue} updateValue={updateValue} deleteValue={deleteValue} addGoal={addGoal} deleteGoal={deleteGoal}
            addActions={addActions} />
        )}

        {!routedValueId && today && !startWizard && loaded.values && loaded.goals && (
          <TodayView values={values} goals={goals} actions={actions} addAction={addAction} updateAction={updateAction} renewAction={renewAction}
            onAddValue={() => onAdd && onAdd('value')} />
        )}

        {selectedValue && tree && (
          <GoalTree key={selectedValue._id} value={selectedValue} goals={filteredGoals} actions={filteredActions}
            reorderGoals={reorderGoals} onAddGoal={() => onAdd && onAdd('goal')} addAction={addAction} updateAction={updateAction}
            renewAction={renewAction} pauseAction={pauseAction} resumeAction={resumeAction} deleteAction={deleteAction} />
        )}

        {/* B-091: a value or goal that's gone (deleted, or a mistyped link) says so instead of an empty page */}
        {isGone({ tree, selectedValue, routeGoalId, routeGoal, loaded }) && (
          <EmptyState illustration="goals" role="status"
            action={<Link to="/app/values" className="btn btn-secondary">{t('detail.back', { title: t('common:nav.values') })}</Link>}>
            {t('errors:NOT_FOUND')}
          </EmptyState>
        )}

        {routeGoal && !tree && (
          <GoalDetail key={routeGoal._id} goal={routeGoal} value={selectedValue} goals={filteredGoals}
            actions={actions.filter((action) => action.goal_id === routeGoal._id)}
            updateGoal={updateGoal} addGoal={addGoal} deleteGoal={deleteGoal} reloadGoals={reloadGoals}
            addAction={addAction} addActions={addActions} updateAction={updateAction} renewAction={renewAction} pauseAction={pauseAction} resumeAction={resumeAction}
            deleteAction={deleteAction} />
        )}

        {adding?.kind === 'value' && (
          <ValueEditor setOpen={closeAdding} currentValues={values} addValue={addValue}
            setSelectedValue={() => {}} />
        )}

        {adding && adding.kind !== 'value' && selectedValue && (
          <GoalEditor value={selectedValue} setOpen={closeAdding} currentGoals={goals} addGoal={addGoal}
            updateGoal={updateGoal} selectedGoal={null} setSelectedGoal={() => {}}
            parentGoalId={adding.kind === 'child' ? routeGoal?._id : null} />
        )}

        {reportOpen && <ReportPage values={values} goals={goals} updateGoal={updateGoal} />}
        {reportHistory && <ReportHistory values={values} />}
        {reportCompare && <ComparePage goals={goals} />}
        {reportSnapshotId && <SnapshotPage reportId={reportSnapshotId} values={values} goals={goals} />}
        {reportRecapId && <RecapPage reportId={reportRecapId} />}
        {map && (loaded.values && loaded.goals ? <MapView values={values} goals={goals} /> : <Skeleton kind="detail" label={t('common:app.loading')} />)}
        {review && <ReviewPage goals={goals} values={values} updateGoal={updateGoal} />}
      </div>
    </section>
  )
});

/** B-091: the routed value or goal isn't there once loading is done (deleted, or a mistyped link). */
function isGone({ tree, selectedValue, routeGoalId, routeGoal, loaded }) {
  if (!loaded.goals) return false;
  if (tree) return !selectedValue && loaded.values;
  return !!routeGoalId && !routeGoal;
}

export default MyCoreSync;
