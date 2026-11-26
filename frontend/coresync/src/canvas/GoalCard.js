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
import { useTranslation } from 'react-i18next';


function ExpandChildren({ eventKey }) {
    const { t } = useTranslation('canvas');
    const [expanded, setExpanded] = useState(false);
    const decoratedOnClick = useAccordionButton(eventKey, () => setExpanded(!expanded));

    return (
      <button
        className={`${styles.btnExpand} btn btn-sm align-self-end`}
        type="button"
        onClick={decoratedOnClick}
      >
        {expanded ? t('goal.card.hide_sub_goals') : t('goal.card.show_sub_goals')}
        <Icon name={expanded ? 'chevron-up' : 'chevron-down'} className="ms-2" />
      </button>
    );
  }

function GoalCard ({ value, goal, childGoals, goals, setSelectedGoal, addGoal, updateGoal, selectedGoal, deleteGoal, actions, addAction, updateAction, deleteAction, hideAchieved = false}) {
    const { profile } = useAuth();
    const confirm = useConfirm();
    const toast = useToast();
    const { t } = useTranslation('canvas');
    const countFor = (type) => actions?.filter((item) => item.type === type).length || 0;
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
            toast.undoable(t('goal.deleted', { title: goal.title }), undo);
        }, (error) => toast.error(error, t('goal.delete_failed')));
    };

    const handleSwitchAchieved = async () => {
        const state = goal.achieved ? t('goal.cascade.state_not_achieved') : t('goal.cascade.state_achieved');
        // Not destructive: "No" (or closing the dialog) still updates this goal, just not its children.
        const update_children = childGoals.length > 0 && await confirm({
            title: t('goal.cascade.title', { state }),
            message: t('goal.cascade.body', { title: goal.title, state }),
            confirmLabel: t('goal.cascade.all'),
            cancelLabel: t('goal.cascade.only_this'),
        });

        updateGoal(profile?._id, goal._id, {achieved: !goal.achieved, update_children}, profile?.token, () => {
            getGoals(profile?._id, profile?.token, () => {}, (error) => {});
        }, (error) => toast.error(error, t('goal.update_failed')));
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
                                        <span className="fw-light">{t('goal.ongoing')}</span>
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
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_delete_tt`}>{t('goal.card.delete')}</Tooltip>}>
                                    <Icon
                                        name="trash"
                                        className={`${styles.nodeActionIcon} me-1 goal-handler`}
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleDelete(), t('goal.card.delete_named', { title: goal.title }))} />
                                </OverlayTrigger>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_edit_tt`}>{t('goal.card.edit')}</Tooltip>}>
                                    <Icon
                                        name="edit"
                                        className={`${styles.nodeActionIcon} me-1 goal-handler`}
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleEdit(), t('goal.card.edit_named', { title: goal.title }))} />
                                </OverlayTrigger>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_addchild_tt`}>{t('goal.card.add_sub_goal')}</Tooltip>}>
                                    <Icon
                                        name="sub-goal"
                                        className={`${styles.nodeActionIcon} me-1 goal-handler`}
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleAddChild(), t('goal.card.add_sub_goal_named', { title: goal.title }))} />
                                </OverlayTrigger>
                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_achieved_tt`}>{
                                    goal.achieved ? t('goal.card.unachieve') : t('goal.card.achieve')
                                }</Tooltip>}>
                                    <Icon
                                        name={switchAchievedIcon}
                                        className={`${styles.nodeActionIcon} me-1 goal-handler`}
                                        style={{
                                            ...contrastColorStyle(value, "--action-color"),
                                            ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
                                        }}
                                        {...clickable(() => handleSwitchAchieved(), `${goal.achieved ? t('goal.card.unachieve') : t('goal.card.achieve')}: ${goal.title}`)} />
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
                                                <div className={`${styles.targetLabel} position-absolute top-0 start-0 translate-middle font-monospace p-1 border-warning rounded-pill`}>{t('target.min_short')}</div>
                                                {goal.min}
                                            </div>
                                        </div>
                                        {(
                                            <div className="flex-shrink-0 ps-2 align-self-center">
                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_min_tt`}>{t('goal.card.add_action')}</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label={t('goal.card.add_action_for', { target: t('target.min') })} onClick={() => handleAddAction("min")}>
                                                        <Icon name="calendar-plus" />
                                                    </Button>
                                                </OverlayTrigger>

                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_min_show_tt`}>{t('goal.card.show_actions', { count: countFor('min') })}</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label={t('goal.card.show_actions_for', { target: t('target.min'), count: countFor('min') })} onClick={() => handleOpenActionDisplay("min")}>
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
                                        <Icon name="warning" className="me-2" /> {t('goal.card.target_missing.min')} <span className="alert-link btn-link" {...clickable(() => handleEdit())}>{t('goal.card.target_add')}</span>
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
                                                <div className={`${styles.targetLabel} position-absolute top-0 start-0 translate-middle font-monospace p-1 border-info rounded-pill`}>{t('target.mid_short')}</div>
                                                {goal.mid}
                                            </div>
                                        </div>
                                        {(
                                            <div className="flex-shrink-0 ps-2 align-self-center">
                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_mid_tt`}>{t('goal.card.add_action')}</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label={t('goal.card.add_action_for', { target: t('target.mid') })} onClick={() => handleAddAction("mid")}>
                                                        <Icon name="calendar-plus" />
                                                    </Button>
                                                </OverlayTrigger>

                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_mid_show_tt`}>{t('goal.card.show_actions', { count: countFor('mid') })}</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label={t('goal.card.show_actions_for', { target: t('target.mid'), count: countFor('mid') })} onClick={() => handleOpenActionDisplay("mid")}>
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
                                        <Icon name="warning" className="me-2" /> {t('goal.card.target_missing.mid')} <span className="alert-link btn-link" {...clickable(() => handleEdit())}>{t('goal.card.target_add')}</span>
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
                                                <div className={`${styles.targetLabel} position-absolute top-0 start-0 translate-middle font-monospace p-1 border-success rounded-pill`}>{t('target.max_short')}</div>
                                                {goal.max}
                                            </div>
                                        </div>
                                        {(
                                            <div className="flex-shrink-0 ps-2 align-self-center">
                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_max_tt`}>{t('goal.card.add_action')}</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label={t('goal.card.add_action_for', { target: t('target.max') })} onClick={() => handleAddAction("max")}>
                                                        <Icon name="calendar-plus" />
                                                    </Button>
                                                </OverlayTrigger>

                                                <OverlayTrigger delay={500} overlay={<Tooltip id={`${goal._id}_max_show_tt`}>{t('goal.card.show_actions', { count: countFor('max') })}</Tooltip>}>
                                                    <Button variant="light" className={styles.actionToolbarButton} aria-label={t('goal.card.show_actions_for', { target: t('target.max'), count: countFor('max') })} onClick={() => handleOpenActionDisplay("max")}>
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
                                        <Icon name="warning" className="me-2" /> {t('goal.card.target_missing.max')} <span className="alert-link btn-link" {...clickable(() => handleEdit())}>{t('goal.card.target_add')}</span>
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