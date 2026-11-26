import { useCanvas } from "../context/CanvasContext";
import GoalsDisplay from "./GoalsDisplay";
import CanvasToolbar from "./CanvasToolbar";
import { useEffect, useState, useMemo, useCallback, useRef, memo } from 'react';
import { useAuth } from "../context/AuthContext";
import { useWindowSize } from "@uidotdev/usehooks";
import { calculateNodeCoordinates } from "../util/positionUtil";
import { getDefaultValuesAPICall } from "../util/api/value.api";
import ValuesDisplay from "./ValuesDisplay";
import ValuesGrid from "./ValuesGrid";
import GoalTree from "./GoalTree";
import GoalDetail from "./GoalDetail";
import TodayView from "./TodayView";
import Alert from 'react-bootstrap/Alert';
import Icon from '../components/common/Icon';
import Reveal from '../components/common/Reveal';
import { useTranslation } from 'react-i18next';
import styles from './canvas.module.css';


/**
 * The canvas. Standalone it keeps "goals open" and "report open" in local state; under the router (CanvasRoute,
 * I-04.01) they are controlled by the URL through `routeValueId`/`routeGoalId`/`onOpenGoals` and
 * `reportOpen`/`onReportOpenChange`.
 */
/**
 * The catalogue entry a value came from (I-03.07): by `template_key`, so a renamed value keeps its description;
 * values created before the key existed fall back to matching the title. Custom values have none.
 */
export function catalogueEntryFor(value, catalogue) {
  if (value.template_key) return catalogue.find((entry) => (entry.template_key || entry._id) === value.template_key) || '';
  if (value.custom) return '';
  return catalogue.find((entry) => entry.title === value.title) || '';
}

const MyCoreSync = memo(function MyCoreSync({
  setOpenCanvas, routeValueId, routeGoalId, onOpenGoals, reportOpen, onReportOpenChange, reservedWidth = 0, addRequest, grid = false, tree = false, today = false, onAdd,
}) {
  const { profile } = useAuth();
  const { t } = useTranslation('canvas');

  const {
    values, goals, actions,
    getValues, addValue, updateValue, deleteValue,
    getGoals, addGoal, updateGoal, deleteGoal,
    getActions, addAction, updateAction, deleteAction
  } = useCanvas();

  const [defaultValues, setDefaultValues] = useState([]);

  useEffect(() => {
    getDefaultValuesAPICall(
      (response) => {
        setDefaultValues(response);
      },
      () => {}
    );
  }, []);

  const [displayValues, setDisplayValues] = useState([]);
  const [selectedValue, setSelectedValue] = useState(null);
  const [selectedGoal, setSelectedGoal] = useState(null);
  const [localOpenGoals, setLocalOpenGoals] = useState(false);
  const routed = typeof onOpenGoals === 'function';
  const routeGoal = routeGoalId ? goals.find((goal) => goal._id === routeGoalId) : null;
  const routedValueId = routeValueId || routeGoal?.value_id || null;
  const openGoals = routed ? !!routedValueId : localOpenGoals;
  const selectedValueRef = useRef(null);

  const windowSize = useWindowSize();
  // The desktop values sidebar (I-04.02) takes part of the window.
  const canvasWidth = windowSize.width ? Math.max(1, windowSize.width - reservedWidth) : windowSize.width;
  const [loadError, setLoadError] = useState("");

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

  // Memoize the displayValues calculation to prevent unnecessary recalculations
  useEffect(() => {
    if (!openGoals) {
      setDisplayValues(
        values.map((valueItem, index) => ({
          ...valueItem,
          coordinates: calculateNodeCoordinates(index, canvasWidth),
          defaultValue: catalogueEntryFor(valueItem, defaultValues)
        }))
      );
    }
  }, [values, canvasWidth, openGoals, defaultValues]);

  // Memoize callback functions
  const handleSetSelectedValue = useCallback((value) => {
    selectedValueRef.current = value;
    setSelectedValue(value);
  }, []);

  const handleSetSelectedGoal = useCallback((goal) => {
    setSelectedGoal(goal);
  }, []);

  const handleSetOpenGoals = useCallback((isOpen) => {
    if (routed) onOpenGoals(isOpen ? selectedValueRef.current?._id || null : null);
    else setLocalOpenGoals(isOpen);
  }, [routed, onOpenGoals]);

  // URL → selection: a deep link (/app/values/:id, /app/goals/:id) or back/forward selects the value (and goal).
  useEffect(() => {
    if (!routed || !routedValueId) return;
    const value = values.find((item) => item._id === routedValueId);
    if (value && selectedValueRef.current?._id !== value._id) handleSetSelectedValue(value);
    if (routeGoal) setSelectedGoal(routeGoal);
  }, [routed, routedValueId, routeGoal, values, handleSetSelectedValue]);

  // Memoize filtered goals and actions
  const filteredGoals = useMemo(() => {
    return selectedValue ? goals.filter((goal) => goal.value_id === selectedValue?._id) : [];
  }, [goals, selectedValue]);

  const filteredActions = useMemo(() => {
    return selectedValue ? actions.filter((action) => action.value_id === selectedValue?._id) : [];
  }, [actions, selectedValue]);

  return (
    <section id="canvas" className={styles.canvas}>
      <Reveal className={styles.canvasContainer} effect="zoom-in" delay={100}>
        <CanvasToolbar
          selectedValue={selectedValue}
          setOpenGoals={handleSetOpenGoals}
          openGoals={openGoals}
          setSelectedValue={handleSetSelectedValue}
          setSelectedGoal={handleSetSelectedGoal}
          selectedGoal={selectedGoal}
          values={values}
          addValue={addValue}
          goals={goals}
          addGoal={addGoal}
          updateGoal={updateGoal}
          reportOpen={reportOpen}
          onReportOpenChange={onReportOpenChange}
          addRequest={addRequest}
        />

        {loadError && (
          <Alert variant="danger" className="m-3" onClose={() => setLoadError("")} dismissible>
            <Icon name="frown" className="me-2" />{loadError}
          </Alert>
        )}

        {!openGoals && grid && (
          <ValuesGrid values={values} goals={goals} updateValue={updateValue} deleteValue={deleteValue}
            onAddValue={() => onAdd && onAdd('value')} />
        )}

        {!openGoals && today && (
          <TodayView values={values} goals={goals} onAddValue={() => onAdd && onAdd('value')} />
        )}

        {!openGoals && !grid && !today && (
          <ValuesDisplay
            values={displayValues}
            goals={goals}
            selectedValue={selectedValue}
            setSelectedValue={handleSetSelectedValue}
            addValue={addValue}
            updateValue={updateValue}
            deleteValue={deleteValue}
            setOpenGoals={handleSetOpenGoals}
          />
        )}

        {selectedValue && openGoals && tree && (
          <GoalTree key={selectedValue._id} value={selectedValue} goals={filteredGoals} actions={filteredActions}
            onAddGoal={() => onAdd && onAdd('goal')} />
        )}

        {routeGoal && openGoals && !tree && (
          <GoalDetail key={routeGoal._id} goal={routeGoal} updateGoal={updateGoal}
            actions={actions.filter((action) => action.goal_id === routeGoal._id)} />
        )}

        {selectedValue && openGoals && !tree && (
          <GoalsDisplay
            goals={filteredGoals}
            actions={filteredActions}
            value={selectedValue}
            addGoal={addGoal}
            updateGoal={updateGoal}
            deleteGoal={deleteGoal}
            setSelectedGoal={handleSetSelectedGoal}
            selectedGoal={selectedGoal}
            addAction={addAction}
            updateAction={updateAction}
            deleteAction={deleteAction}
          />
        )}
      </Reveal>
    </section>
  )
});

export default MyCoreSync;