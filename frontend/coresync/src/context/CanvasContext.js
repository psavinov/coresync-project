import React, { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react';
import { addValueAPICall, archiveValueAPICall, getValuesAPICall, reorderValuesAPICall, restoreValueAPICall, updateValueAPICall } from '../util/api/value.api';
import { addGoalAPICall, archiveGoalAPICall, getGoalsAPICall, restoreGoalAPICall, updateGoalAPICall } from '../util/api/goal.api';
import { addActionAPICall, archiveActionAPICall, getActionsAPICall, restoreActionAPICall, updateActionAPICall } from '../util/api/action.api';

const CanvasContext = createContext();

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

  /** Value-related routines */
  const getValues = useCallback((userId, token, successCallback, errorCallback) => {
    getValuesAPICall(userId, token,
      (response) => {
        setValues(sortValues(response));
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      });
  }, []);

  const addValue = useCallback((userId, valueData, token, successCallback, errorCallback) => {
    addValueAPICall(userId, valueData, token,
      (response) => {
        setValues(prevValues => sortValues([...prevValues, response]));
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      }
    );
  }, []);

  const updateValue = useCallback((userId, valueId, valueData, token, successCallback, errorCallback) => {
    updateValueAPICall(userId, valueId, token, valueData,
      (response) => {
        setValues(prevValues => sortValues(prevValues.map(item => (item._id === valueId ? response : item))));
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      }
    );
  }, []);

  // Deletes are soft (I-04.06): the item is archived with its children and `successCallback(response, undo)`
  // gets an `undo(onDone, onError)` that restores it on the server and reloads the canvas.
  const reload = useCallback((userId, token, done = () => {}, fail = () => {}) => {
    let pending = 3;
    const settle = () => { pending -= 1; if (!pending) done(); };
    getValuesAPICall(userId, token, (r) => { setValues(sortValues(r)); settle(); }, fail);
    getGoalsAPICall(userId, token, (r) => { setGoals(r); settle(); }, fail);
    getActionsAPICall(userId, token, (r) => { setActions(r); settle(); }, fail);
  }, []);

  const undoWith = useCallback((restoreCall, userId, id, token) => (onDone = () => {}, onError = () => {}) => {
    restoreCall(userId, id, token, () => reload(userId, token, onDone, onError), onError);
  }, [reload]);

  const deleteValue = useCallback((userId, valueId, token, successCallback, errorCallback) => {
    archiveValueAPICall(userId, valueId, token,
      (response) => {
        setValues(prevValues => prevValues.filter(item => item._id !== valueId));
        setGoals(prevGoals => prevGoals.filter(item => item.value_id !== valueId));
        setActions(prevActions => prevActions.filter(item => item.value_id !== valueId));
        successCallback(response, undoWith(restoreValueAPICall, userId, valueId, token));
      },
      (error) => errorCallback(error));
  }, [undoWith]);

  /** Goal-related routines */
  const getGoals = useCallback((userId, token, successCallback, errorCallback) => {
    getGoalsAPICall(userId, token,
      (response) => {
        setGoals(response);
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      });
  }, []);

  const addGoal = useCallback((userId, goalData, token, successCallback, errorCallback) => {
    addGoalAPICall(userId, goalData, token,
      (response) => {
        setGoals(prevGoals => [...prevGoals, response]);
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      }
    );
  }, []);

  const updateGoal = useCallback((userId, goalId, goalData, token, successCallback, errorCallback) => {
    updateGoalAPICall(userId, goalId, token, goalData,
      (response) => {
        setGoals(prevGoals => prevGoals.map(item => {
          if (item._id === goalId) {
            return response;
          }
          return item;
        }));
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      }
    );
  }, []);

  const deleteGoal = useCallback((userId, goalId, token, successCallback, errorCallback) => {
    archiveGoalAPICall(userId, goalId, token,
      (response) => {
        const gone = subtreeIds(goalsRef.current, goalId);
        setGoals(prevGoals => prevGoals.filter(item => !gone.has(item._id)));
        setActions(prevActions => prevActions.filter(item => !gone.has(item.goal_id)));
        successCallback(response, undoWith(restoreGoalAPICall, userId, goalId, token));
      },
      (error) => errorCallback(error));
  }, [undoWith]);

/** Action-related routines */
const getActions = useCallback((userId, token, successCallback, errorCallback) => {
  getActionsAPICall(userId, token,
    (response) => {
      setActions(response);
      successCallback(response);
    },
    (error) => {
      errorCallback(error);
    });
}, []);

const addAction = useCallback((userId, actionData, token, successCallback, errorCallback) => {
  addActionAPICall(userId, actionData, token,
    (response) => {
      setActions(prevActions => [...prevActions, response]);
      successCallback(response);
    },
    (error) => {
      errorCallback(error);
    }
  );
}, []);

const updateAction = useCallback((userId, actionId, actionData, token, successCallback, errorCallback) => {
  updateActionAPICall(userId, actionId, token, actionData,
    (response) => {
      setActions(prevActions => prevActions.map(item => {
        if (item._id === actionId) {
          return response;
        }
        return item;
      }));
      successCallback(response);
    },
    (error) => {
      errorCallback(error);
    }
  );
}, []);

const deleteAction = useCallback((userId, actionId, token, successCallback, errorCallback) => {
  archiveActionAPICall(userId, actionId, token,
    (response) => {
      setActions(prevActions => prevActions.filter(item => item._id !== actionId));
      successCallback(response, undoWith(restoreActionAPICall, userId, actionId, token));
    },
    (error) => errorCallback(error));
}, [undoWith]);

  // I-04.10: optimistic; a failure (e.g. STALE_ORDER from another tab) puts the old order back.
  const reorderValues = useCallback((userId, ids, token, successCallback, errorCallback) => {
    const before = values;
    const byId = new Map(before.map((v) => [v._id, v]));
    setValues(ids.map((id, position) => ({ ...byId.get(id), position })).filter((v) => v._id));
    reorderValuesAPICall(userId, ids, token,
      (response) => { setValues(sortValues(response)); successCallback(response); },
      (error) => { setValues(before); errorCallback(error); });
  }, [values]);

  // Memoize the context value to prevent unnecessary re-renders
  const contextValue = useMemo(() => ({
    values, goals, actions,
    getValues, addValue, updateValue, deleteValue, reorderValues,
    getGoals, addGoal, updateGoal, deleteGoal,
    getActions, addAction, updateAction, deleteAction
  }), [
    values, goals, actions,
    getValues, addValue, updateValue, deleteValue, reorderValues,
    getGoals, addGoal, updateGoal, deleteGoal,
    getActions, addAction, updateAction, deleteAction
  ]);

  return (
    <CanvasContext.Provider value={contextValue}>
      {children}
    </CanvasContext.Provider>
  );
};

export const useCanvas = () => useContext(CanvasContext);
