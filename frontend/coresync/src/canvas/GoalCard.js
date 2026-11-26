import React, { useState } from 'react';
import { useAccordionButton } from 'react-bootstrap/AccordionButton';
import Accordion from 'react-bootstrap/Accordion';
import Card from 'react-bootstrap/Card';
import Row from 'react-bootstrap/Row';
import Col from 'react-bootstrap/Col';
import Alert from 'react-bootstrap/Alert';
import { formatDisplayDate } from '../util/dates';
import { contrastColorStyle } from '../util/colorUtil';
import GoalEditor from './GoalEditor';
import { useAuth } from '../context/AuthContext';
import OverlayTrigger from 'react-bootstrap/OverlayTrigger';
import Tooltip from 'react-bootstrap/Tooltip';
import { useCanvas } from '../context/CanvasContext';
import { Button } from 'react-bootstrap';
import ActionEditor from './ActionEditor';
import ActionsDisplay from './ActionsDisplay';
import { clickable } from '../util/a11y';
import Icon from '../components/common/Icon';
import styles from './canvas.module.css';
import { useTheme } from '../theme/ThemeContext';
import { valueColorVars } from '../theme/valuePalette';
import { useConfirm, useToast } from '../components/feedback/FeedbackProvider';


function ExpandChildren({ eventKey }) {
    const [expanded, setExpanded] = useState(false);
    const decoratedOnClick = useAccordionButton(eventKey, () => setExpanded(!expanded));

    return (
      <button
        className={`${styles.btnExpand} btn btn-sm align-self-end`}
        type="button"
        onClick={decoratedOnClick}
      >
        {expanded ? "Hide child goals" : "Show child goals"}
        <Icon name={expanded ? 'chevron-up' : 'chevron-down'} className="ms-2" />
      </button>
    );
  }

function GoalCard ({ value, goal, childGoals, goals, setSelectedGoal, addGoal, updateGoal, selectedGoal, deleteGoal, actions, addAction, updateAction, deleteAction, hideAchieved = false}) {
    const { profile } = useAuth();
    const confirm = useConfirm();
    const toast = useToast();
    const { getGoals } = useCanvas();

    const [openEditGoal, setOpenEditGoal] = useState(false);
    const [parentGoalId, setParentGoalId] = useState(null);


    const handleEdit = () => {
        setParentGoalId(null);
        setOpenEditGoal(true);
    };

    const handleAddChild = () => {
        setParentGoalId(goal._id);
        setOpenEditGoal(true);
    }

    // Soft delete with Undo (I-04.06): child goals and actions go with it and come back with Undo.
    const handleDelete = () => {
        deleteGoal(profile?._id, goal._id, profile?.token, (response, undo) => {
            setSelectedGoal(null);
            toast.undoable(`Deleted '${goal.title}'.`, undo);
        }, (error) => toast.error(error, 'An error occurred while deleting the goal.'));
    };

    const handleSwitchAchieved = async () => {
        const state = goal.achieved ? 'not achieved' : 'achieved';
        // Not destructive: "No" (or closing the dialog) still updates this goal, just not its children.
        const update_children = childGoals.length > 0 && await confirm({
            title: `Mark child goals as ${state} too?`,
            message: `Goal '${goal.title}' has children goals, do you want to mark them as ${state} as well?`,
            confirmLabel: 'Yes, all of them',
            cancelLabel: 'Only this goal',
        });

        updateGoal(profile?._id, goal._id, {achieved: !goal.achieved, update_children}, profile?.token, () => {
            getGoals(profile?._id, profile?.token, () => {}, (error) => {});
        }, (error) => toast.error(error, 'An error occurred while updating the goal.'));
    };

    const [openActionEditor, setOpenActionEditor] = useState(false);
    const [openActionDisplay, setOpenActionDisplay] = useState(false);
    const [actionType, setActionType] = useState("");

    const handleAddAction = (type) => {
        setActionType(type);
        setOpenActionEditor(true)
    };

    const handleOpenActionDisplay = (type) => {
        setActionType(type);
        setOpenActionDisplay(true)
    };

    const { resolved: theme } = useTheme();
    const switchAchievedIcon = goal.achieved ? "uncheck" : "check";

    return (
        <Card onClick={(event) => { if (!event.target?.closest?.(".goal-handler")) { event.stopPropagation(); setSelectedGoal(goal);}}}>
            <Card.Header className="pb-0">
                <Row className="ps-md-4 pt-sm-4 mb-2">
                    <Col md={2} className={`position-relative ${styles.canvasGoalNode} m-auto d-flex flex-column ${selectedGoal?._id === goal._id ? styles.selectedGoal : ""}`} style={{...valueColorVars(value.color, theme), borderRadius: "8px"}}>
                        {goal.achieved && (
                            <div className={`${styles.labelBadge} position-absolute top-0 start-0 translate-middle font-monospace text-center border-success rounded-circle text-success`}>
                                <Icon name="check" className="mx-1 my-2" />
                            </div>
                        )}
                        <div className={styles.canvasNodeTitle}>
                            {goal.title}
                        </div>
                        <div className={styles.canvasNodeBody} style={{marginTop: "0px", ...contrastColorStyle(value)}}>
                            <Row>
                                <Col className={`pt-2 font-monospace ${styles.goalDeadline}`}>
                                    {goal.deadline && (
                                        <span className="fw-light"><Icon name="calendar-check" /> {formatDisplayDate(goal.deadline)}</span>
                                    )}

                                    {!goal.deadline && (
                                        <span className="fw-light">Lifetime goal</span>
                                    )}
                                </Col>
                            </Row>
                        </div>
                        <div className={`${styles.canvasNodeFooter} d-flex flex-grow-1`}>
                            <Col className="d-flex align-items-and">
                                <div className={`${styles.canvasNodeWeight} align-self-end`}>
                                {goal.weight}
                                </div>
                            </Col>
                            <Col className={`d-flex align-items-end flex-grow-1 flex-row-reverse ${styles.nodeActionsRow}`}>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_delete_tt`}>Delete goal</Tooltip>}>
                                    <Icon
                                        name="trash"
                                        className={`${styles.nodeActionIcon} me-1 goal-handler`}
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleDelete(), `Delete goal ${goal.title}`)} />
                                </OverlayTrigger>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_edit_tt`}>Edit goal</Tooltip>}>
                                    <Icon
                                        name="edit"
                                        className={`${styles.nodeActionIcon} me-1 goal-handler`}
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleEdit(), `Edit goal ${goal.title}`)} />
                                </OverlayTrigger>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_addchild_tt`}>Add child goal</Tooltip>}>
                                    <Icon
                                        name="sub-goal"
                                        className={`${styles.nodeActionIcon} me-1 goal-handler`}
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleAddChild(), `Add child goal ${goal.title}`)} />
                                </OverlayTrigger>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_achieved_tt`}>{
                                    goal.achieved ? "Mark as not achieved" : "Mark as achieved"
                                }</Tooltip>}>
                                    <Icon
                                        name={switchAchievedIcon}
                                        className={`${styles.nodeActionIcon} me-1 goal-handler`}
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleSwitchAchieved(), goal.achieved ? `Mark ${goal.title} as not achieved` : `Mark ${goal.title} as achieved`)} />
                                </OverlayTrigger>
                            </Col>
                        </div>
                    </Col>
                    <Col md={10} className="d-flex flex-column p-4">
                        <Row className="w-100 m-auto">
                            <Col className="m-2">
                                {goal.min && (
                                    <div className="d-flex">
                                        <div className="w-100">
                                            <div className={`${styles.goalMin} bg-warning bg-opacity-50 position-relative`}>
                                                <div className={`${styles.targetLabel} position-absolute top-0 start-0 translate-middle font-monospace p-1 border-warning rounded-pill`}>min.</div>
                                                {goal.min}
                                            </div>
                                        </div>
                                        {(
                                            <div className="flex-shrink-0 ps-2 align-self-center">
                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_min_tt`}>Add minimum target reminder</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label="Add minimum target reminder" onClick={() => handleAddAction("min")}>
                                                        <Icon name="calendar-plus" />
                                                    </Button>
                                                </OverlayTrigger>

                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_min_show_tt`}>Show minimum target action reminders</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label="Show minimum target action reminders" onClick={() => handleOpenActionDisplay("min")}>
                                                        <Icon name="calendar" />
                                                        <span className={styles.actionCountLabel}>
                                                            {
                                                                (() => {
                                                                                                    const filtered = actions?.filter((item) => item.type === "min");
                                                                    return (filtered?.length > 9 ? "9+" : filtered?.length)
                                                                })()
                                                            }
                                                        </span>
                                                    </Button>
                                                </OverlayTrigger>
                                            </div>
                                        )}
                                    </div>
                                )}

                                {!goal.min && (
                                    <Alert variant="secondary" className="m-2 p-1 align-self-center">
                                        <Icon name="warning" className="me-2" /> No minimum target set for this goal!
                                    </Alert>
                                )}
                            </Col>
                        </Row>
                        <Row className="w-100 m-auto">
                            <Col className="m-2">
                                {goal.mid && (
                                    <div className="d-flex">
                                        <div className="w-100">
                                            <div className={`${styles.goalMid} bg-info bg-opacity-50 position-relative`}>
                                                <div className={`${styles.targetLabel} position-absolute top-0 start-0 translate-middle font-monospace p-1 border-info rounded-pill`}>100%</div>
                                                {goal.mid}
                                            </div>
                                        </div>
                                        {(
                                            <div className="flex-shrink-0 ps-2 align-self-center">
                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_mid_tt`}>Add acceptable target reminder</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label="Add acceptable target reminder" onClick={() => handleAddAction("mid")}>
                                                        <Icon name="calendar-plus" />
                                                    </Button>
                                                </OverlayTrigger>

                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_mid_show_tt`}>Show acceptable target action reminders</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label="Show acceptable target action reminders" onClick={() => handleOpenActionDisplay("mid")}>
                                                        <Icon name="calendar" />
                                                        <span className={styles.actionCountLabel}>
                                                           {
                                                            (() => {
                                                                const filtered = actions?.filter((item) => item.type === "mid");
                                                                return (filtered?.length > 9 ? "9+" : filtered?.length)
                                                            })()
                                                           }
                                                        </span>
                                                    </Button>
                                                </OverlayTrigger>
                                            </div>
                                        )}
                                    </div>

                                )}

                                {!goal.mid && (
                                    <Alert variant="secondary" className="m-2 p-1 align-self-center">
                                        <Icon name="warning" className="me-2" /> No acceptable target set for this goal!
                                    </Alert>
                                )}
                            </Col>
                        </Row>
                        <Row className="w-100 m-auto">
                            <Col className="m-2">
                                {goal.max && (
                                    <div className="d-flex">
                                        <div className="w-100">
                                            <div className={`${styles.goalMax} bg-success bg-opacity-50 position-relative`}>
                                                <div className={`${styles.targetLabel} position-absolute top-0 start-0 translate-middle font-monospace p-1 border-success rounded-pill`}>max.</div>
                                                {goal.max}
                                            </div>
                                        </div>
                                        {(
                                            <div className="flex-shrink-0 ps-2 align-self-center">
                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_max_tt`}>Add maximum target reminder</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label="Add maximum target reminder" onClick={() => handleAddAction("max")}>
                                                        <Icon name="calendar-plus" />
                                                    </Button>
                                                </OverlayTrigger>

                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_max_show_tt`}>Show maximum target action reminders</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label="Show maximum target action reminders" onClick={() => handleOpenActionDisplay("max")}>
                                                        <Icon name="calendar" />
                                                        <span className={styles.actionCountLabel}>
                                                            {
                                                                (() => {
                                                                    const filtered = actions?.filter((item) => item.type === "max");
                                                                    return (filtered?.length > 9 ? "9+" : filtered?.length)
                                                                })()
                                                            }
                                                        </span>
                                                    </Button>
                                                </OverlayTrigger>
                                            </div>
                                        )}
                                    </div>
                                )}

                                {!goal.max && (
                                    <Alert variant="secondary" className="m-2 p-1 align-self-center">
                                        <Icon name="warning" className="me-2" /> No maximum target set for this goal!
                                    </Alert>
                                )}
                            </Col>
                        </Row>
                    </Col>
                </Row>
                {childGoals.length > 0 && (
                    <Row className="d-flex justify-content-end">
                        <ExpandChildren eventKey={`children_${goal._id}`} />
                    </Row>
                )}
            </Card.Header>
            {childGoals.length > 0 && (
                <Accordion.Collapse eventKey={`children_${goal._id}`}>
                    <Card.Body className="pe-0">
                        {childGoals.map((childGoal) => (
                            <GoalCard
                                key={childGoal._id}
                                goal={childGoal}
                                childGoals={goals.filter((item) => item.parent_goal_id === childGoal._id && (!hideAchieved || !item.achieved))}
                                hideAchieved={hideAchieved}
                                goals={goals}
                                value={value}
                                selectedGoal={selectedGoal}
                                setSelectedGoal={setSelectedGoal}
                                addGoal={addGoal}
                                updateGoal={updateGoal}
                                deleteGoal={deleteGoal}
                                actions={actions.filter((item) => item.goal_id === childGoal._id)}
                                addAction={addAction}
                                updateAction={updateAction}
                                deleteAction={deleteAction}
                            />
                        ))}
                    </Card.Body>
                </Accordion.Collapse>
            )}

            {openEditGoal && (
                <GoalEditor
                    setOpen={setOpenEditGoal}
                    currentGoals={goals}
                    addGoal={addGoal}
                    updateGoal={updateGoal}
                    selectedGoal={parentGoalId ? null : goal }
                    value={value}
                    setSelectedGoal={setSelectedGoal}
                    parentGoalId={parentGoalId}
                />
            )}

            {openActionEditor && (
                <ActionEditor
                    setOpen={setOpenActionEditor}
                    goal={goal}
                    value={value}
                    type={actionType}
                    addAction={addAction}
                />
            )}

            {openActionDisplay && (
                <ActionsDisplay
                    setOpen={setOpenActionDisplay}
                    goal={goal}
                    value={value}
                    actions={actions.filter((item) => item.goal_id === goal._id && item.type === actionType)}
                    type={actionType}
                    addAction={addAction}
                    updateAction={updateAction}
                    deleteAction={deleteAction}
                />

            )}
        </Card>
    );
};

export default GoalCard;