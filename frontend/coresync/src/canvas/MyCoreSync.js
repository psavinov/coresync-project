import { useCanvas } from "../context/CanvasContext";
import GoalsDisplay from "./GoalsDisplay";
import CanvasToolbar from "./CanvasToolbar";
import { useEffect, useState, useMemo, useCallback, memo } from 'react';
import { useAuth } from "../context/AuthContext";
import { useWindowSize } from "@uidotdev/usehooks";
import { calculateNodeCoordinates } from "../util/positionUtil";
import { getDefaultValuesAPICall } from "../util/api/value.api";
import ValuesDisplay from "./ValuesDisplay";
import Alert from 'react-bootstrap/Alert';
import Icon from '../components/common/Icon';
import Reveal from '../components/common/Reveal';
import styles from './canvas.module.css';


const MyCoreSync = memo(function MyCoreSync({ setOpenCanvas }) {
  const { profile } = useAuth();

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
  const [openGoals, setOpenGoals] = useState(false);

  const windowSize = useWindowSize();
  const [loadError, setLoadError] = useState("");

  // Load once per user; token refreshes don't need a reload (FE-07: failures are shown).
  const userId = profile?._id;
  const token = profile?.token;
  useEffect(() => {
    if (!userId || !token) return;
    const onError = (error) => setLoadError(error?.message || "Unable to load your CoreSync data, please try again later.");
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
          coordinates: calculateNodeCoordinates(index, windowSize.width),
          defaultValue: valueItem.custom ? '' : defaultValues.find((defaultValue) => defaultValue.title === valueItem.title)
        }))
      );
    }
  }, [values, windowSize.width, openGoals, defaultValues]);

  // Memoize callback functions
  const handleSetSelectedValue = useCallback((value) => {
    setSelectedValue(value);
  }, []);

  const handleSetSelectedGoal = useCallback((goal) => {
    setSelectedGoal(goal);
  }, []);

  const handleSetOpenGoals = useCallback((isOpen) => {
    setOpenGoals(isOpen);
  }, []);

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
        />

        {loadError && (
          <Alert variant="danger" className="m-3" onClose={() => setLoadError("")} dismissible>
            <Icon name="frown" className="me-2" />{loadError}
          </Alert>
        )}

        {!openGoals && (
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

        {selectedValue && openGoals && (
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