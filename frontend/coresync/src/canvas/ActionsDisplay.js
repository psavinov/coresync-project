import { useState } from "react";
import 'react-bootstrap-typeahead/css/Typeahead.css';
import Modal from 'react-bootstrap/Modal';
import Form from 'react-bootstrap/Form';
import Row from 'react-bootstrap/Row';
import Col from 'react-bootstrap/Col';
import Button from 'react-bootstrap/Button';
import Alert from 'react-bootstrap/Alert';
import Spinner from 'react-bootstrap/Spinner';
import { getRandomActionQuote } from "../util/constants/popularActionQuotes";
import Table from 'react-bootstrap/Table';
import { formatDisplayDateTime } from "../util/dates";
import OverlayTrigger from 'react-bootstrap/OverlayTrigger';
import Tooltip from 'react-bootstrap/Tooltip';
import { useAuth } from "../context/AuthContext";
import ActionEditor, { RECURRENCE_RULES, normalizeRepeatRule } from "./ActionEditor";
import useStableRandom from "../util/useStableRandom";
import { clickable } from "../util/a11y";
import DialogShell from "../components/common/DialogShell";
import Icon from '../components/common/Icon';
import styles from './canvas.module.css';
import Illustration from '../illustrations/Illustration';
import { useConfirm } from '../components/feedback/FeedbackProvider';

function ActionsDisplay({goal, value, actions, setOpen, type, deleteAction, updateAction, addAction}) {
  const { profile } = useAuth();
  const confirm = useConfirm();
  const randomActionQuote = useStableRandom(getRandomActionQuote);

  const [loading] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [currentAction, setCurrentAction] = useState(null);

  const [openEditAction, setOpenEditAction] = useState(false);

  const handleAddAction = () => {
    setCurrentAction(null);
    setOpenEditAction(true);
  };

  const handleEditAction = (action) => {
    setCurrentAction(action);
    setOpenEditAction(true);
  };

  const handleDeleteAction = async (action) => {
    const ok = await confirm({
      title: 'Delete action?',
      message: `"${action.summary}" and its reminders will be removed.`,
      confirmLabel: 'Delete',
      danger: true,
    });
    if (ok) {
      deleteAction(profile._id, action._id, profile.token, () => {}, (error) => {
        setErrorMessage(error?.message || "An error occurred while deleting the action.");
      });
    }
  };

  return (
    <DialogShell className="action-modal" onClose={loading ? undefined : () => setOpen(false)} labelledBy="actions-title">
      <Modal.Dialog centered={true} fullscreen="md-down" size="xl" className="add-entity-modal">
        {loading && (
          <div className="spinner-overlay d-flex">
            <Spinner animation="border" role="status" className="loading-spinner">
              <span className="visually-hidden">Loading...</span>
            </Spinner>
          </div>
        )}
        <Modal.Header closeButton={!loading} onHide={() => setOpen(false)}>
          <Modal.Title as="h2" id="actions-title" className="h4">Actions</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {errorMessage && (
            <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
                <Icon name="frown" className="me-2" /><b>{errorMessage}</b>
            </Alert>
          )}
          <div className="d-flex justify-content-center">
            <Form className="w-90 " onSubmit={(event) => event.preventDefault()}>
              {!actions?.length && (
                <>
                  <div className="d-flex flex-column align-items-center h-100">
                    <Illustration name="today" className="mb-3" />
                    <Alert variant="warning" className="m-auto align-self-center mb-5">
                        <Icon name="alert" className="me-2" /> You don't have any actions for the "{goal.title}" goal, <span className="alert-link btn-link" {...clickable(() => handleAddAction())}>create one</span>, and start moving towards your goal!
                    </Alert>

                    <figure className="text-center m-auto mt-5">
                        <blockquote className="blockquote">
                            <p>{randomActionQuote.quote}</p>
                        </blockquote>
                        <figcaption className="blockquote-footer">
                            {randomActionQuote.author}
                        </figcaption>
                    </figure>
                  </div>
                </>
              )}

              {actions?.length > 0 && (
                <>
                  <div className="d-flex flex-row">
                    <div className="pe-2 text-start">
                      <b>Value:</b>
                    </div>
                    <div className="flex-grow-1 text-start">
                      {value.title} (<b>{value.weight}</b>)
                    </div>
                  </div>
                  <div className="d-flex flex-row border-bottom">
                    <div className="pe-2 text-start">
                    <b>Goal:</b>
                    </div>
                    <div className="flex-grow-1 text-start">
                      {goal.title} (<b>{goal.weight}</b>)
                    </div>
                  </div>
                  <Row className="my-3">
                    <Col className="pb-1 text-end">
                      <OverlayTrigger delay={200} overlay={<Tooltip id={`${goal._id}_add_act_tt`}>Add new action</Tooltip>}>
                        <Button variant="light" size="sm" onClick={() => handleAddAction()}>
                          <Icon name="calendar-plus" />
                        </Button>
                      </OverlayTrigger>
                    </Col>
                    <Table striped bordered hover responsive>
                      <thead>
                        <tr>
                          <th>Summary</th>
                          <th>Date</th>
                          <th className={`text-center ${styles.actionsColumn}`}></th>
                        </tr>
                      </thead>
                      <tbody>
                        {actions.map((action) => (
                          <tr key={action._id}>
                            <td className="align-middle">{action.summary}</td>
                            <td className="align-middle">{(() => {
                              const startDate = formatDisplayDateTime(action.start_date);
                              if (!action.repeat) {
                                  return startDate;
                              }

                              const endDate = formatDisplayDateTime(action.end_date);
                              const repeatRule = action.repeat_rule;

                              return (
                                <>
                                  {startDate} - {endDate}<br/>(repeat {RECURRENCE_RULES[normalizeRepeatRule(repeatRule)].label.toLowerCase()})
                                </>
                              );
                            })()
                            }</td>
                            <td className={`text-center align-middle ${styles.actionsColumn}`}>
                              <OverlayTrigger delay={200} overlay={<Tooltip id={`${action._id}_edit_tt`}>Edit action</Tooltip>}>
                                <Button className="me-1" variant="light" size="sm" onClick={() => handleEditAction(action)}>
                                  <Icon name="edit" />
                                </Button>
                              </OverlayTrigger>
                              <OverlayTrigger delay={200} overlay={<Tooltip id={`${action._id}_delete_tt`}>Delete action</Tooltip>}>
                                <Button variant="light" size="sm" onClick={() => handleDeleteAction(action)}>
                                  <Icon name="trash" />
                                </Button>
                              </OverlayTrigger>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </Table>
                  </Row>
                </>
              )}
            </Form>
          </div>

          {openEditAction && (
            <ActionEditor
              action={currentAction}
              setOpen={setOpenEditAction}
              goal={goal}
              value={value}
              type={type}
              addAction={addAction}
              updateAction={updateAction}
            />
          )}

        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setOpen(false)} disabled={loading}>Close</Button>
        </Modal.Footer>
      </Modal.Dialog>
    </DialogShell>
  );
}

export default ActionsDisplay;