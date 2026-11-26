import { useState, useEffect } from "react";
import 'react-bootstrap-typeahead/css/Typeahead.css';
import Modal from 'react-bootstrap/Modal';
import Form from 'react-bootstrap/Form';
import Col from 'react-bootstrap/Col';
import Row from 'react-bootstrap/Row';
import Tab from 'react-bootstrap/Tab';
import Tabs from 'react-bootstrap/Tabs';
import Button from 'react-bootstrap/Button';
import Alert from 'react-bootstrap/Alert';
import Spinner from 'react-bootstrap/Spinner';
import { formatDisplayDate, toApiDate, toDate, tomorrow } from "../util/dates";
import OverlayTrigger from 'react-bootstrap/OverlayTrigger';
import DatePickerPopover from '../util/DatePickerPopover';
import { useAuth } from "../context/AuthContext";
import DialogShell from "../components/common/DialogShell";
import Icon from '../components/common/Icon';

function GoalEditor({value, selectedGoal, setOpen, currentGoals, addGoal, setSelectedGoal, updateGoal, parentGoalId}) {
  const { profile } = useAuth();

  const [loading, setLoading] = useState(false);
  const [weight, setWeight] = useState(selectedGoal?.weight || 1);
  const [errorMessage, setErrorMessage] = useState("");
  const [section, setSection] = useState('details');
  const [hasDeadline, setHasDeadline] = useState(!!selectedGoal?.deadline || false);
  // Kept as a Date; only formatted for display (FE-03: no parsing of locale strings).
  const [deadline, setDeadline] = useState(toDate(selectedGoal?.deadline));
  const [title, setTitle] = useState(selectedGoal?.title || "") ;
  const [min, setMin] = useState(selectedGoal?.min || "");
  const [max, setMax] = useState(selectedGoal?.max || "");
  const [mid, setMid] = useState(selectedGoal?.mid || "");

  const handleSave = () => {
    setLoading(true);

    const goalObject = {
      title: title.trim(),
      weight: parseInt(weight),
      value_id: value._id,
      min,
      mid,
      max,
      update_children: false
    };

    // The API only changes fields that are sent, so an explicit null clears the deadline.
    goalObject.deadline = hasDeadline
      ? toApiDate(deadline || tomorrow())
      : null;

    if (parentGoalId) {
      goalObject.parent_goal_id = parentGoalId;
    }

    if (selectedGoal) {
      updateGoal(
        profile._id, selectedGoal._id, goalObject, profile.token,
        (response) => {
          setSelectedGoal(response);
          setLoading(false);
          setOpen(false);
        },
        (error) => {
          setLoading(false);
          setErrorMessage(error?.message || "Unable to update a goal, please try again later.")
        }
      );
      return;
    }

    addGoal(
      profile._id, goalObject, profile.token,
      (response) => {
        setSelectedGoal(response);
        setLoading(false);
        setOpen(false);
      },
      (error) => {
        setLoading(false);
        setErrorMessage(error?.message || "Unable to create a goal, please try again later.")
      }
    );
  };

  const [sameTitle, setSameTitle] = useState(false);

  useEffect(() => {
    // Same value only, case-insensitive, ignoring the goal being edited (FE-03).
    const normalized = title.trim().toLowerCase();
    if (normalized && currentGoals.find(goal => goal.value_id === value._id && goal._id !== selectedGoal?._id && goal.title.trim().toLowerCase() === normalized)) {
      setSameTitle(true);
    } else {
      setSameTitle(false);
    }
  }, [title, setSameTitle, currentGoals, selectedGoal, value._id]);

  const [openDatePicker, setOpenDatePicker] = useState(false);


  const deadlinePopover = DatePickerPopover({
    show: openDatePicker,
    selectedDate: deadline || tomorrow(),
    selectedCallback: (date) => {
      setDeadline(date);
      setOpenDatePicker(false);
    },
    fromDate: tomorrow(),
    toYear: new Date().getFullYear() + 100
  });

  return (
    <DialogShell className="goal-modal" onClose={loading ? undefined : () => setOpen(false)} labelledBy="goal-editor-title">
      <Modal.Dialog centered={true} fullscreen="sm-down" className="add-entity-modal">
        {loading && (
          <div className="spinner-overlay d-flex">
            <Spinner animation="border" role="status" className="loading-spinner">
              <span className="visually-hidden">Loading...</span>
            </Spinner>
          </div>
        )}
        <Modal.Header closeButton={!loading} onHide={() => setOpen(false)}>
          <Modal.Title as="h2" id="goal-editor-title" className="h4 text-truncate">{title || "New Goal"}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {errorMessage && (
            <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
                <Icon name="frown" className="me-2" /><b>{errorMessage}</b>
            </Alert>
          )}
          <div className="d-flex justify-content-center">
            <Form className="w-90 " onSubmit={(event) => event.preventDefault()}>
              <Tabs
                id="goal-tabs"
                activeKey={section}
                onSelect={(selectedSection) => setSection(selectedSection)}
                className="mb-3"
                justify
                variant="pills"
              >
                <Tab eventKey="details" title="Details">
                 <Row className="my-2">
                  <Col className="text-justify">
                      <Form.Control
                        type="text"
                        id="customTitle"
                        isInvalid={sameTitle}
                        aria-describedby="customTitleHelpBlock"
                        placeholder="Enter your goal here..."
                        value={title}
                        onChange={(event) => setTitle(event.target.value)}
                      />
                      {sameTitle && (
                        <Form.Control.Feedback className="text-justify d-block helper-text" type="invalid">
                          You already have a goal with the same title. Please use a different goal title.
                        </Form.Control.Feedback>
                      )}
                      <Form.Text className="fw-light helper-text" id="customTitleHelpBlock" muted>
                        Enter the title of the goal you want to add, typically one phrase should be enough. Make sure that it reflects the essence of the goal.
                      </Form.Text>
                  </Col>
                 </Row>
                 <Row className="my-2">
                    <Col className="text-justify">
                      <Form.Label>Weight: <b>{weight}</b></Form.Label>
                      <Form.Range aria-describedby="weightHelpBlock" min={1} max={5} step={1} value={weight} onChange={(event) => setWeight(event.target.value)}/>
                      <Form.Text className="fw-light helper-text" id="weightHelpBlock" muted>
                        Weight indicates the importance or priority of the goal to you, with a minimum of 1(less important) and a maximum of 5(more important).
                      </Form.Text>
                    </Col>
                  </Row>
                  <Row className="my-2">
                    <Col className="text-justify">
                      <Form.Check // prettier-ignore
                        type="switch"
                        aria-describedby="dealinetHelpBlock"
                        id="custom-switch"
                        className="mt-3"
                        checked={hasDeadline}
                        label="Set Deadline"
                        onChange={(event) => setHasDeadline(event.target.checked)}
                      />
                      <Form.Text className="fw-light helper-text" id="dealinetHelpBlock" muted>
                        A deadline transforms a dream into a goal, providing a sense of urgency and direction. Lifetime goals don't have a deadline.
                      </Form.Text>

                      <OverlayTrigger className="" trigger="click" placement="top" overlay={deadlinePopover} show={openDatePicker}>
                        <input
                          id="dob"
                          type="text"
                          className="form-control mt-2"
                          placeholder="Deadline"
                          value={formatDisplayDate(deadline || tomorrow())}
                          onClick={() => setOpenDatePicker(true)}
                          readOnly={true}
                          style={{visibility: hasDeadline ? "visible" : "hidden"}}
                        />
                      </OverlayTrigger>
                    </Col>
                  </Row>
                </Tab>
                <Tab eventKey="measurements" title="Measurements">
                  <Row className="my-3">
                    <Col className="text-justify">
                    <Form.Control
                        as="textarea"
                        rows={2}
                        id="min"
                        aria-describedby="minHelpBlock"
                        placeholder="Describe minimum goal target..."
                        value={min}
                        onChange={(event) => setMin(event.target.value)}
                        style={{resize: "none"}}
                      />
                      <Form.Text className="fw-light helper-text" id="minHelpBlock" muted>
                        The baseline threshold representing the minimum acceptable level of progress or achievement, ensuring forward momentum.
                      </Form.Text>
                    </Col>
                  </Row>
                  <Row className="my-3">
                    <Col className="text-justify">
                      <Form.Control
                        as="textarea"
                        rows={2}
                        id="mid"
                        aria-describedby="midHelpBlock"
                        placeholder="Describe acceptable goal target..."
                        value={mid}
                        onChange={(event) => setMid(event.target.value)}
                        style={{resize: "none"}}
                      />
                      <Form.Text className="fw-light helper-text" id="midHelpBlock" muted>
                        The ideal or optimal level of attainment, signifying successful and satisfactory accomplishment of the goal.
                      </Form.Text>
                    </Col>
                  </Row>
                  <Row className="my-3">
                    <Col className="text-justify" style={{paddingBottom: "2px"}}>
                      <Form.Control
                        as="textarea"
                        rows={2}
                        id="max"
                        aria-describedby="maxHelpBlock"
                        placeholder="Describe maximum goal target..."
                        value={max}
                        onChange={(event) => setMax(event.target.value)}
                        style={{resize: "none"}}
                      />
                      <Form.Text className="fw-light helper-text" id="maxHelpBlock" muted>
                        The highest achievable level or peak of potential goal success, setting ambitious yet realistic aspirations.
                      </Form.Text>
                    </Col>
                  </Row>
                </Tab>
              </Tabs>
            </Form>
          </div>

        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setOpen(false)} disabled={loading}>Close</Button>
          <Button variant="primary" onClick={handleSave} disabled={loading || sameTitle || !title.trim()}>Save</Button>
        </Modal.Footer>
      </Modal.Dialog>
    </DialogShell>
  );
}

export default GoalEditor;