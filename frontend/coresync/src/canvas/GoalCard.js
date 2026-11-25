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


function ExpandChildren({ eventKey }) {
    const [expanded, setExpanded] = useState(false);
    const decoratedOnClick = useAccordionButton(eventKey, () => setExpanded(!expanded));

    return (
      <button
        className="btn-expand btn btn-sm align-self-end"
        type="button"
        onClick={decoratedOnClick}
      >
        {expanded ? "Hide child goals" : "Show child goals"}
        <i className={`ms-2 bi bi-chevron-${expanded ? 'up' : 'down'}`}></i>
      </button>
    );
  }

function GoalCard ({ value, goal, childGoals, goals, setSelectedGoal, addGoal, updateGoal, selectedGoal, deleteGoal, actions, addAction, updateAction, deleteAction, hideAchieved = false}) {
    const { profile } = useAuth();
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

    const handleDelete = () => {
        if (window.confirm(`Are you sure you want to delete '${goal.title}' goal?`)) {
            deleteGoal(profile?._id, goal._id, profile?.token, () => setSelectedGoal(null), (error) => {
                window.alert(error.message || "An error occurred while deleting the goal.")
            });
        }
      };

    const handleSwitchAchieved = () => {
        const statusText = goal.achieved ?
            `Goal '${goal.title}' has children goals, do you want to mark them as not achieved as well?` :
            `Goal '${goal.title}' has children goals, do you want to mark them as achieved as well?`;

        let update_children = false;

        if (childGoals.length && window.confirm(statusText)) {
            update_children = true;
        }

        updateGoal(profile?._id, goal._id, {achieved: !goal.achieved, update_children}, profile?.token, () => {
            getGoals(profile?._id, profile?.token, () => {}, (error) => {});
        }, (error) => {
            window.alert(error.message || "An error occurred while updating the goal.")
        });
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

    const switchAchievedIcon = goal.achieved ? "bi-x-circle-fill" : "bi-check-circle-fill";

    return (
        <Card onClick={(event) => { if (!event.target?.classList?.contains("goal-handler")) { event.stopPropagation(); setSelectedGoal(goal);}}}>
            <Card.Header className="pb-0">
                <Row className="ps-md-4 pt-sm-4 mb-2">
                    <Col md={2} className={`position-relative canvas-goal-node m-auto d-flex flex-column ${selectedGoal?._id === goal._id ? "selected-goal" : ""}`} style={{borderColor: value.color, borderRadius: "8px"}}>
                        {goal.achieved && (
                            <div className="label-badge bg-white position-absolute top-0 start-0 translate-middle font-monospace text-center border border-success rounded-circle text-success">
                                <i className="bi bi-check-circle-fill mx-1 my-2"></i>
                            </div>
                        )}
                        <div className="canvas-node-title">
                            {goal.title}
                        </div>
                        <div className="canvas-node-body" style={{backgroundColor: value.color, marginTop: "0px", ...contrastColorStyle(value)}}>
                            <Row>
                                <Col className="pt-2 font-monospace goal-deadline">
                                    {goal.deadline && (
                                        <span className="fw-light"><i className="bi bi-calendar-check"></i> {formatDisplayDate(goal.deadline)}</span>
                                    )}

                                    {!goal.deadline && (
                                        <span className="fw-light">Lifetime goal</span>
                                    )}
                                </Col>
                            </Row>
                        </div>
                        <div className="canvas-node-footer d-flex flex-grow-1" style={{backgroundColor: value.color}}>
                            <Col className="d-flex align-items-and">
                                <div className="canvas-node-weight align-self-end">
                                {goal.weight}
                                </div>
                            </Col>
                            <Col className="d-flex align-items-end flex-grow-1 flex-row-reverse node-actions-row">
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_delete_tt`}>Delete goal</Tooltip>}>
                                    <i
                                        className="bi bi-trash-fill node-action-icon me-1 goal-handler"
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleDelete(), `Delete goal ${goal.title}`)}>
                                    </i>
                                </OverlayTrigger>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_edit_tt`}>Edit goal</Tooltip>}>
                                    <i
                                        className="bi bi-pencil-fill node-action-icon me-1 goal-handler"
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleEdit(), `Edit goal ${goal.title}`)}
                                    ></i>
                                </OverlayTrigger>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_addchild_tt`}>Add child goal</Tooltip>}>
                                    <i
                                        className="bi bi-node-plus-fill node-action-icon me-1 goal-handler"
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleAddChild(), `Add child goal ${goal.title}`)}
                                    ></i>
                                </OverlayTrigger>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_achieved_tt`}>{
                                    goal.achieved ? "Mark as not achieved" : "Mark as achieved"
                                }</Tooltip>}>
                                    <i
                                        className={`bi ${switchAchievedIcon} node-action-icon me-1 goal-handler`}
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleSwitchAchieved(), goal.achieved ? `Mark ${goal.title} as not achieved` : `Mark ${goal.title} as achieved`)}
                                    ></i>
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
                                            <div className="goal-min bg-warning bg-opacity-50 position-relative">
                                                <div className="target-label position-absolute top-0 start-0 translate-middle font-monospace p-1 border border-warning rounded-pill bg-white">min.</div>
                                                {goal.min}
                                            </div>
                                        </div>
                                        {(
                                            <div className="flex-shrink-0 ps-2 align-self-center">
                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_min_tt`}>Add minimum target reminder</Tooltip>}>
                                                    <Button variant="light" className="action-toolbar-button" onClick={() => handleAddAction("min")}>
                                                        <i className="bi bi-calendar-plus"></i>
                                                    </Button>
                                                </OverlayTrigger>

                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_min_show_tt`}>Show minimum target action reminders</Tooltip>}>
                                                    <Button variant="light" className="action-toolbar-button" onClick={() => handleOpenActionDisplay("min")}>
                                                        <i className="bi bi-calendar2"></i>
                                                        <span className="action-count-label">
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
                                        <i className="bi bi-exclamation-triangle me-2"></i> No minimum target set for this goal!
                                    </Alert>
                                )}
                            </Col>
                        </Row>
                        <Row className="w-100 m-auto">
                            <Col className="m-2">
                                {goal.mid && (
                                    <div className="d-flex">
                                        <div className="w-100">
                                            <div className="goal-mid bg-info bg-opacity-50 position-relative">
                                                <div className="target-label position-absolute top-0 start-0 translate-middle font-monospace p-1 border border-info rounded-pill bg-white">100%</div>
                                                {goal.mid}
                                            </div>
                                        </div>
                                        {(
                                            <div className="flex-shrink-0 ps-2 align-self-center">
                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_mid_tt`}>Add acceptable target reminder</Tooltip>}>
                                                    <Button variant="light" className="action-toolbar-button" onClick={() => handleAddAction("mid")}>
                                                        <i className="bi bi-calendar-plus"></i>
                                                    </Button>
                                                </OverlayTrigger>

                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_mid_show_tt`}>Show acceptable target action reminders</Tooltip>}>
                                                    <Button variant="light" className="action-toolbar-button" onClick={() => handleOpenActionDisplay("mid")}>
                                                        <i className="bi bi-calendar2"></i>
                                                        <span className="action-count-label">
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
                                        <i className="bi bi-exclamation-triangle me-2"></i> No acceptable target set for this goal!
                                    </Alert>
                                )}
                            </Col>
                        </Row>
                        <Row className="w-100 m-auto">
                            <Col className="m-2">
                                {goal.max && (
                                    <div className="d-flex">
                                        <div className="w-100">
                                            <div className="goal-max bg-success bg-opacity-50 position-relative">
                                                <div className="target-label position-absolute top-0 start-0 translate-middle font-monospace p-1 border border-success rounded-pill bg-white">max.</div>
                                                {goal.max}
                                            </div>
                                        </div>
                                        {(
                                            <div className="flex-shrink-0 ps-2 align-self-center">
                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_max_tt`}>Add maximum target reminder</Tooltip>}>
                                                    <Button variant="light" className="action-toolbar-button" onClick={() => handleAddAction("max")}>
                                                        <i className="bi bi-calendar-plus"></i>
                                                    </Button>
                                                </OverlayTrigger>

                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_max_show_tt`}>Show maximum target action reminders</Tooltip>}>
                                                    <Button variant="light" className="action-toolbar-button" onClick={() => handleOpenActionDisplay("max")}>
                                                        <i className="bi bi-calendar2"></i>
                                                        <span className="action-count-label">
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
                                        <i className="bi bi-exclamation-triangle me-2"></i> No maximum target set for this goal!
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