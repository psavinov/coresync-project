import React, { createContext, useCallback, useContext, useState, useMemo } from 'react';
import { addValueAPICall, deleteValueAPICall, getValuesAPICall, updateValueAPICall } from '../util/api/value.api';
import { addGoalAPICall, deleteGoalAPICall, getGoalsAPICall, updateGoalAPICall } from '../util/api/goal.api';
import { addActionAPICall, deleteActionAPICall, getActionsAPICall, updateActionAPICall } from '../util/api/action.api';

const CanvasContext = createContext();

// Values are always shown most important first (FE-14).
const sortByWeight = (values) => [...values].sort((a, b) => b.weight - a.weight);

export const CanvasProvider = ({ children }) => {
  const [values, setValues] = useState([]);
  const [goals, setGoals] = useState([]);
  const [actions, setActions] = useState([]);

  /** Value-related routines */
  const getValues = useCallback((userId, token, successCallback, errorCallback) => {
    getValuesAPICall(userId, token,
      (response) => {
        setValues(sortByWeight(response));
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      });
  }, []);

  const addValue = useCallback((userId, valueData, token, successCallback, errorCallback) => {
    addValueAPICall(userId, valueData, token,
      (response) => {
        setValues(prevValues => sortByWeight([...prevValues, response]));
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
        setValues(prevValues => sortByWeight(prevValues.map(item => (item._id === valueId ? response : item))));
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      }
    );
  }, []);

  const deleteValue = useCallback((userId, valueId, token, successCallback, errorCallback) => {
    deleteValueAPICall(userId, valueId, token,
      (response) => {
        setValues(prevValues => prevValues.filter(item => item._id !== valueId));
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      }
    );
  }, []);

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
    deleteGoalAPICall(userId, goalId, token,
      (response) => {
        setGoals(prevGoals => prevGoals.filter(item => item._id !== goalId));
        successCallback(response);
      },
      (error) => {
        errorCallback(error);
      }
    );
  }, []);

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
  deleteActionAPICall(userId, actionId, token,
    (response) => {
      setActions(prevActions => prevActions.filter(item => item._id !== actionId));
      successCallback(response);
    },
    (error) => {
      errorCallback(error);
    }
  );
}, []);

  // Memoize the context value to prevent unnecessary re-renders
  const contextValue = useMemo(() => ({
    values, goals, actions,
    getValues, addValue, updateValue, deleteValue,
    getGoals, addGoal, updateGoal, deleteGoal,
    getActions, addAction, updateAction, deleteAction
  }), [
    values, goals, actions,
    getValues, addValue, updateValue, deleteValue,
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
