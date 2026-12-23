import React, { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react';
import i18n from '../i18n';
import { useConfirm } from '../components/feedback/FeedbackProvider';
import { versionTag } from '../util/api/client';
import { addValueAPICall, archiveValueAPICall, getValuesAPICall, reorderValuesAPICall, restoreValueAPICall, updateValueAPICall } from '../util/api/value.api';
import { addGoalAPICall, archiveGoalAPICall, getGoalsAPICall, reorderGoalsAPICall, restoreGoalAPICall, updateGoalAPICall } from '../util/api/goal.api';
import { addActionAPICall, addActionsBatchAPICall, archiveActionAPICall, deleteActionAPICall, getActionsAPICall, pauseActionAPICall, renewActionAPICall, restoreActionAPICall, resumeActionAPICall, updateActionAPICall } from '../util/api/action.api';
import { reminderSet } from '../util/push';

const CanvasContext = createContext();

/**
 * B-115: siblings in the user's own order (`position` within one value / parent goal); goals without one (not migrated
 * yet) follow, oldest first. The list API stays oldest-first (cursor paging), so the tree sorts with this.
 */
export const compareGoals = (a, b) => ((a.position ?? Infinity) - (b.position ?? Infinity))
  || String(a.create_date || '').localeCompare(String(b.create_date || '')) || String(a._id).localeCompare(String(b._id));

// The user's own order (I-04.10, `position`); values without one (not migrated yet) follow, most important first
// (FE-14). The API sorts the same way.
export const sortValues = (values) => [...values].sort((a, b) => (a.position ?? Infinity) - (b.position ?? Infinity)
  || b.weight - a.weight || String(a.title).localeCompare(String(b.title)));

/** Goal ids under `rootId` (inclusive), following parent_goal_id. */
const subtreeIds = (goals, rootId) => {
  const ids = new Set([rootId]);
  const frontier = [rootId];
  while (frontier.length) {
    const parent = frontier.pop();
    for (const goal of goals) {
      if (goal.parent_goal_id === parent && !ids.has(goal._id)) {
        ids.add(goal._id);
        frontier.push(goal._id);
      }
    }
  }
  return ids;
};

export const CanvasProvider = ({ children }) => {
  const [values, setValues] = useState([]);
  const [goals, setGoals] = useState([]);
  const [actions, setActions] = useState([]);
  const goalsRef = useRef(goals);
  goalsRef.current = goals;
  const valuesRef = useRef(values);
  valuesRef.current = values;
  const actionsRef = useRef(actions);
  actionsRef.current = actions;
  const confirm = useConfirm();
  // I-15.06: own edits still in flight per item id. A second quick edit of the same item can't know the version the
  // first one will produce, so it goes without If-Match (our own edits never conflict with each other).
  const inFlight = useRef(new Map());
  const guard = useCallback((list, id) => {
    const busy = inFlight.current.get(id) || 0;
    inFlight.current.set(id, busy + 1);
    const done = () => {
      const left = (inFlight.current.get(id) || 1) - 1;
      if (left) inFlight.current.set(id, left); else inFlight.current.delete(id);
    };
    return { ifMatch: busy ? undefined : versionTag(list.find((item) => item._id === id)), done };
  }, []);
  // I-04.16: false until the first load, so pages show skeletons instead of an empty state.
  const [loaded, setLoaded] = useState({ values: false, goals: false, actions: false });
  const markLoaded = useCallback((key) => setLoaded((prev) => (prev[key] ? prev : { ...prev, [key]: true })), []);

  /**
   * Optimistic changes (I-04.16): the list changes at once; the server's answer replaces the item, and a failure
   * rolls back only what this call changed (the caller shows the error toast).
   */
  const optimisticUpdate = useCallback((setList, id, patch, sort = (l) => l) => {
    let before = null;
    setList((list) => sort(list.map((item) => {
      if (item._id !== id) return item;
      before = item;
      return { ...item, ...patch };
    })));
    return {
      commit: (response) => setList((list) => sort(list.map((item) => (item._id === id ? response : item)))),
      rollback: () => setList((list) => sort(list.map((item) => (item._id === id && before ? before : item)))),
    };
  }, []);

  const optimisticCreate = useCallback((setList, data, sort = (l) => l) => {
    const tempId = `pending-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    setList((list) => sort([...list, { ...data, _id: tempId, pending: true }]));
    return {
      commit: (response) => setList((list) => sort(list.map((item) => (item._id === tempId ? response : item)))),
      rollback: () => setList((list) => list.filter((item) => item._id !== tempId)),
    };
  }, []);

  const optimisticRemove = useCallback((setList, keep, sort = (l) => l) => {
    let removed = [];
    setList((list) => { removed = list.filter((item) => !keep(item)); return list.filter(keep); });
    return { rollback: () => setList((list) => sort([...list, ...removed.filter((r) => !list.some((i) => i._id === r._id))])) };
  }, []);

  // Reload the whole canvas from the server.
  const reload = useCallback((userId, token, done = () => {}, fail = () => {}) => {
    let pending = 3;
    const settle = () => { pending -= 1; if (!pending) done(); };
    getValuesAPICall(userId, token, (r) => { setValues(sortValues(r)); settle(); }, fail);
    getGoalsAPICall(userId, token, (r) => { setGoals(r); settle(); }, fail);
    getActionsAPICall(userId, token, (r) => { setActions(r); settle(); }, fail);
  }, []);

  // I-15.06: another device saved this item since it was loaded (412). The caller keeps the user's input and shows
  // the error; this offers to load the latest version of everything.
  const offerReload = useCallback(async (error, userId, token) => {
    if (error?.status !== 412 && error?.code !== 'PRECONDITION_FAILED') return;
    const ok = await confirm({
      title: i18n.t('errors:conflict.title'),
      message: i18n.t('errors:conflict.message'),
      confirmLabel: i18n.t('errors:conflict.reload'),
    });
    if (ok) reload(userId, token);
  }, [confirm, reload]);

  // First load of one list: also marked loaded when it fails, so the page leaves its skeleton (FE-07 shows the error).
  const load = useCallback((apiCall, store, key) => (userId, token, successCallback, errorCallback) => {
    apiCall(userId, token,
      (response) => {
        store(response);
        markLoaded(key);
        successCallback(response);
      },
      (error) => {
        markLoaded(key);
        errorCallback(error);
      });
  }, [markLoaded]);

  /** Value-related routines */
  const getValues = useMemo(() => load(getValuesAPICall, (response) => setValues(sortValues(response)), 'values'), [load]);

  const addValue = useCallback((userId, valueData, token, successCallback, errorCallback) => {
    const change = optimisticCreate(setValues, { position: Number.MAX_SAFE_INTEGER, ...valueData }, sortValues);
    addValueAPICall(userId, valueData, token,
      (response) => { change.commit(response); successCallback(response); },
      (error) => { change.rollback(); errorCallback(error); });
  }, [optimisticCreate]);

  const updateValue = useCallback((userId, valueId, valueData, token, successCallback, errorCallback) => {
    const { ifMatch, done } = guard(valuesRef.current, valueId);   // I-15.06
    const change = optimisticUpdate(setValues, valueId, valueData, sortValues);
    updateValueAPICall(userId, valueId, token, valueData,
      (response) => { done(); change.commit(response); successCallback(response); },
      (error) => { done(); change.rollback(); offerReload(error, userId, token); errorCallback(error); }, { ifMatch });
  }, [optimisticUpdate, offerReload, guard]);

  // Deletes are soft (I-04.06): the item is archived with its children and `successCallback(response, undo)`
  // gets an `undo(onDone, onError)` that restores it on the server and reloads the canvas.
  const undoWith = useCallback((restoreCall, userId, id, token) => (onDone = () => {}, onError = () => {}) => {
    restoreCall(userId, id, token, () => reload(userId, token, onDone, onError), onError);
  }, [reload]);

  const deleteValue = useCallback((userId, valueId, token, successCallback, errorCallback) => {
    const changes = [
      optimisticRemove(setValues, (item) => item._id !== valueId, sortValues),
      optimisticRemove(setGoals, (item) => item.value_id !== valueId),
      optimisticRemove(setActions, (item) => item.value_id !== valueId),
    ];
    archiveValueAPICall(userId, valueId, token,
      (response) => successCallback(response, undoWith(restoreValueAPICall, userId, valueId, token)),
      (error) => { changes.forEach((c) => c.rollback()); errorCallback(error); });
  }, [undoWith, optimisticRemove]);

  /** Goal-related routines */
  const getGoals = useMemo(() => load(getGoalsAPICall, setGoals, 'goals'), [load]);

  const addGoal = useCallback((userId, goalData, token, successCallback, errorCallback) => {
    const change = optimisticCreate(setGoals, goalData);
    addGoalAPICall(userId, goalData, token,
      (response) => { change.commit(response); successCallback(response); },
      (error) => { change.rollback(); errorCallback(error); });
  }, [optimisticCreate]);

  const updateGoal = useCallback((userId, goalId, goalData, token, successCallback, errorCallback) => {
    const { update_children: _children, ...patch } = goalData;   // the cascade is applied by the server (callers reload)
    const { ifMatch, done } = guard(goalsRef.current, goalId);      // I-15.06
    const change = optimisticUpdate(setGoals, goalId, patch);
    updateGoalAPICall(userId, goalId, token, goalData,
      (response) => { done(); change.commit(response); successCallback(response); },
      (error) => { done(); change.rollback(); offerReload(error, userId, token); errorCallback(error); }, { ifMatch });
  }, [optimisticUpdate, offerReload, guard]);

  const deleteGoal = useCallback((userId, goalId, token, successCallback, errorCallback) => {
    const gone = subtreeIds(goalsRef.current, goalId);
    const changes = [
      optimisticRemove(setGoals, (item) => !gone.has(item._id)),
      optimisticRemove(setActions, (item) => !gone.has(item.goal_id)),
    ];
    archiveGoalAPICall(userId, goalId, token,
      (response) => successCallback(response, undoWith(restoreGoalAPICall, userId, goalId, token)),
      (error) => { changes.forEach((c) => c.rollback()); errorCallback(error); });
  }, [undoWith, optimisticRemove]);

  /** Action-related routines (a reminder on a saved action may offer browser notifications once, I-11.15) */
  const getActions = useMemo(() => load(getActionsAPICall, setActions, 'actions'), [load]);

  const addAction = useCallback((userId, actionData, token, successCallback, errorCallback) => {
    const change = optimisticCreate(setActions, actionData);
    addActionAPICall(userId, actionData, token,
      (response) => { change.commit(response); if (response?.notify) reminderSet(); successCallback(response); },
      (error) => { change.rollback(); errorCallback(error); });
  }, [optimisticCreate]);

  /**
   * Several new actions in one request (I-03.13). `successCallback(created, undo)`: one `undo(onDone, onError)` removes
   * all of them again (they're brand new, so they're deleted rather than archived).
   */
  const addActions = useCallback((userId, list, token, successCallback, errorCallback) => {
    addActionsBatchAPICall(userId, list, token,
      (created) => {
        setActions((current) => [...current, ...created]);
        const ids = new Set(created.map((a) => a._id));
        const undo = (onDone = () => {}, onError = () => {}) => {
          setActions((current) => current.filter((a) => !ids.has(a._id)));
          Promise.all(created.map((a) => deleteActionAPICall(userId, a._id, token)))
            .then(() => onDone(), (error) => reload(userId, token, () => onError(error), onError));
        };
        successCallback(created, undo);
      },
      errorCallback);
  }, [reload]);

  const updateAction = useCallback((userId, actionId, actionData, token, successCallback, errorCallback) => {
    const { ifMatch, done } = guard(actionsRef.current, actionId);   // I-15.06
    const change = optimisticUpdate(setActions, actionId, actionData);
    updateActionAPICall(userId, actionId, token, actionData,
      (response) => { done(); change.commit(response); if (response?.notify) reminderSet(); successCallback(response); },
      (error) => { done(); change.rollback(); offerReload(error, userId, token); errorCallback(error); }, { ifMatch });
  }, [optimisticUpdate, offerReload, guard]);

  // I-04.28, I-04.30: not optimistic (the server works out the paused days); its answer replaces the action.
  const replacing = useCallback((actionId, successCallback) => (response) => {
    setActions((list) => list.map((item) => (item._id === actionId ? response : item)));
    successCallback?.(response);
  }, []);
  const renewAction = useCallback((userId, actionId, token, successCallback, errorCallback) => {
    renewActionAPICall(userId, actionId, token, replacing(actionId, successCallback), errorCallback);
  }, [replacing]);
  const pauseAction = useCallback((userId, actionId, until, token, successCallback, errorCallback) => {
    pauseActionAPICall(userId, actionId, until, token, replacing(actionId, successCallback), errorCallback);
  }, [replacing]);
  const resumeAction = useCallback((userId, actionId, token, successCallback, errorCallback) => {
    resumeActionAPICall(userId, actionId, token, replacing(actionId, successCallback), errorCallback);
  }, [replacing]);

  const deleteAction = useCallback((userId, actionId, token, successCallback, errorCallback) => {
    const change = optimisticRemove(setActions, (item) => item._id !== actionId);
    archiveActionAPICall(userId, actionId, token,
      (response) => successCallback(response, undoWith(restoreActionAPICall, userId, actionId, token)),
      (error) => { change.rollback(); errorCallback(error); });
  }, [undoWith, optimisticRemove]);

  // I-04.10: optimistic; a failure (e.g. STALE_ORDER from another tab) puts the old order back.
  const reorderValues = useCallback((userId, ids, token, successCallback, errorCallback) => {
    const before = values;
    const byId = new Map(before.map((v) => [v._id, v]));
    setValues(ids.map((id, position) => ({ ...byId.get(id), position })).filter((v) => v._id));
    reorderValuesAPICall(userId, ids, token,
      (response) => { setValues(sortValues(response)); successCallback(response); },
      (error) => { setValues(before); errorCallback(error); });
  }, [values]);

  // B-115: optimistic, like values; a failure (e.g. STALE_ORDER from another tab) puts the old positions back.
  const reorderGoals = useCallback((userId, order, token, successCallback, errorCallback) => {
    const before = goals;
    const positions = new Map(order.ids.map((id, position) => [id, position]));
    setGoals((now) => now.map((goal) => (positions.has(goal._id) ? { ...goal, position: positions.get(goal._id) } : goal)));
    reorderGoalsAPICall(userId, order, token,
      (response) => {
        const saved = new Map((response || []).map((goal) => [goal._id, goal.position]));
        setGoals((now) => now.map((goal) => (saved.has(goal._id) ? { ...goal, position: saved.get(goal._id) } : goal)));
        successCallback?.(response);
      },
      (error) => { setGoals(before); errorCallback?.(error); });
  }, [goals]);

  // Memoize the context value to prevent unnecessary re-renders
  const contextValue = useMemo(() => ({
    values, goals, actions, loaded,
    getValues, addValue, updateValue, deleteValue, reorderValues,
    getGoals, addGoal, updateGoal, deleteGoal, reorderGoals,
    getActions, addAction, addActions, updateAction, renewAction, pauseAction, resumeAction, deleteAction
  }), [
    values, goals, actions, loaded,
    getValues, addValue, updateValue, deleteValue, reorderValues,
    getGoals, addGoal, updateGoal, deleteGoal, reorderGoals,
    getActions, addAction, addActions, updateAction, renewAction, pauseAction, resumeAction, deleteAction
  ]);

  return (
    <CanvasContext.Provider value={contextValue}>
      {children}
    </CanvasContext.Provider>
  );
};

export const useCanvas = () => useContext(CanvasContext);
