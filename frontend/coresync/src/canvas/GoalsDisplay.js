import React, { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import Accordion from 'react-bootstrap/Accordion';
import GoalCard from './GoalCard';
import Alert from 'react-bootstrap/Alert';
import { getRandomGoalQuote } from '../util/constants/popularGoalQuotes';
import { useState } from 'react';
import GoalEditor from './GoalEditor';
import { Form } from 'react-bootstrap';
import useStableRandom from '../util/useStableRandom';
import { clickable } from '../util/a11y';
import Icon from '../components/common/Icon';
import styles from './canvas.module.css';
import Illustration from '../illustrations/Illustration';


function GoalsDisplay ({ value, goals, addGoal, updateGoal, setSelectedGoal, selectedGoal, deleteGoal, actions, addAction, updateAction, deleteAction}) {
  const { t } = useTranslation('canvas');
    const [rootGoals, setRootGoals] = useState(goals.filter(goal => !goal.parent_goal_id));
    const randomGoalQuote = useStableRandom(getRandomGoalQuote);
    const [openEditGoal, setOpenEditGoal] = useState(false);
    const [hideAchieved, setHideAchieved] = useState(false);

    useEffect(() => {
        setRootGoals(goals.filter(goal => !goal.parent_goal_id && (!hideAchieved || !goal.achieved)));
    }, [hideAchieved, setRootGoals, goals]);

    return (
        <div className={styles.goalsContainer}>
            <Form.Check // prettier-ignore
                type="switch"
                id="hide-achieved-switch"
                className="my-2 text-justify"
                checked={hideAchieved}
                label={t('goal.hide_achieved')}
                onChange={(event) => setHideAchieved(event.target.checked)}
            />
            {(rootGoals.length > 0) && (
                <Accordion alwaysOpen>
                    {rootGoals.map((goal) => {
                        const childGoals = goals.filter(childGoal => childGoal.parent_goal_id === goal._id && (!hideAchieved || !childGoal.achieved));
                        return (
                            <GoalCard
                                key={goal._id}
                                goal={goal}
                                childGoals={childGoals}
                                goals={goals}
                                value={value}
                                addGoal={addGoal}
                                updateGoal={updateGoal}
                                setSelectedGoal={setSelectedGoal}
                                selectedGoal={selectedGoal}
                                deleteGoal={deleteGoal}
                                hideAchieved={hideAchieved}
                                actions={actions.filter(action => action.goal_id === goal._id)}
                                addAction={addAction}
                                updateAction={updateAction}
                                deleteAction={deleteAction}
                            />
                        );
                    })}
                </Accordion>
            )}

            {!rootGoals.length && (
                <div className="d-flex flex-column align-items-center h-100">
                    <Illustration name="goals" className="mb-3" />
                    <Alert variant="warning" className="m-0 align-self-center">
                        <Icon name="alert" className="me-2" /> {t('goal.empty')} <span className="alert-link btn-link" {...clickable(() => setOpenEditGoal(true))}>{t('goal.empty_cta')}</span>
                    </Alert>

                    <figure className="text-center m-auto">
                        <blockquote className="blockquote">
                            <p>{randomGoalQuote.quote}</p>
                        </blockquote>
                        <figcaption className="blockquote-footer">
                            {randomGoalQuote.author}
                        </figcaption>
                    </figure>
                </div>
            )}

            {openEditGoal && (
                <GoalEditor
                    setOpen={setOpenEditGoal}
                    currentGoals={goals}
                    addGoal={addGoal}
                    updateGoal={updateGoal}
                    selectedGoal={null}
                    value={value}
                    setSelectedGoal={setSelectedGoal}
                />
            )}
        </div>
    );
};

export default GoalsDisplay;