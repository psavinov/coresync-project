import { useState, useEffect } from "react";
import { getDefaultValuesAPICall } from "../util/api/value.api";
import ColorPicker from "../components/common/ColorPicker";
import { Typeahead } from 'react-bootstrap-typeahead';
import 'react-bootstrap-typeahead/css/Typeahead.css';
import Modal from 'react-bootstrap/Modal';
import Form from 'react-bootstrap/Form';
import Col from 'react-bootstrap/Col';
import Row from 'react-bootstrap/Row';
import Button from 'react-bootstrap/Button';
import Alert from 'react-bootstrap/Alert';
import Spinner from 'react-bootstrap/Spinner';
import { useAuth } from "../context/AuthContext";
import DialogShell from "../components/common/DialogShell";
import Icon from '../components/common/Icon';

function ValueEditor({selectedValue, setOpen, currentValues, addValue, setSelectedValue, updateValue}) {
  const { profile } = useAuth();

  const [isCustom, setIsCustom] = useState(false);
  const [loading, setLoading] = useState(false);
  const [color, setColor] = useState(selectedValue?.color || '#ffffff');
  const [weight, setWeight] = useState(selectedValue?.weight || 1);
  const [errorMessage, setErrorMessage] = useState("");

  const handleSave = () => {
    setLoading(true);

    const valueObject = selectedValue ? {
      color,
      weight: parseInt(weight),
      title: selectedValue.title,
      custom: selectedValue.custom
    } : {
      title: title.trim(),
      color,
      weight: parseInt(weight),
      custom: isCustom
    };

    if (selectedValue) {
      updateValue(
        profile._id, selectedValue._id, valueObject, profile.token,
        (response) => {
          setSelectedValue(response);
          setLoading(false);
          setOpen(false);
        },
        (error) => {
          setLoading(false);
          setErrorMessage(error?.message || "Unable to update a value, please try again later.")
        }
      );
      return;
    }

    addValue(
      profile._id, valueObject, profile.token,
      (response) => {
        setSelectedValue(response);
        setLoading(false);
        setOpen(false);
      },
      (error) => {
        setLoading(false);
        setErrorMessage(error?.message || "Unable to create a value, please try again later.")
      }
    );
  };

  const [defaultValues, setDefaultValues] = useState([]);
  const [title, setTitle] = useState(selectedValue?.title || "") ;
  const [sameTitle, setSameTitle] = useState(false);
  const [selectedDefaultValue, setSelectedDefaultValue] = useState([]);

  useEffect(() => {
    getDefaultValuesAPICall(
      (response) => {
        setDefaultValues(response);
      },
      (error) => {
        setErrorMessage(error.message || "Unable to fetch default values, please try again later.")
      }
    );
  }, [setDefaultValues]);

  useEffect(() => {
    const normalized = (title || '').trim().toLowerCase();
    // Case-insensitive, ignoring the value being edited (the API enforces the same rule).
    if (normalized && currentValues.find(value => value._id !== selectedValue?._id && value.title.trim().toLowerCase() === normalized)) {
      setSameTitle(true);
    } else {
      setSameTitle(false);
    }
  }, [title, setSameTitle, currentValues, selectedValue]);

  useEffect(() => {
    if (selectedDefaultValue.length) {
      setTitle(selectedDefaultValue[0].title);
    }
  }, [selectedDefaultValue]);

  const filterByCallback = (option, props) => {
    return option.title.toLowerCase().indexOf(props.text.toLowerCase()) !== -1 ||
      option.description.toLowerCase().indexOf(props.text.toLowerCase()) !== -1;
  };

  return (
    <DialogShell className="value-modal" onClose={loading ? undefined : () => setOpen(false)} labelledBy="value-editor-title">
      <Modal.Dialog centered={true} fullscreen="sm-down" className="add-entity-modal">
        {loading && (
          <div className="spinner-overlay d-flex">
            <Spinner animation="border" role="status" className="loading-spinner">
              <span className="visually-hidden">Loading...</span>
            </Spinner>
          </div>
        )}
        <Modal.Header closeButton={!loading} onHide={() => setOpen(false)}>
          <Modal.Title as="h2" id="value-editor-title" className="h4">{title || "New Value"}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          {errorMessage && (
            <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
                <Icon name="frown" className="me-2" /><b>{errorMessage}</b>
            </Alert>
          )}
          <div className="d-flex justify-content-center">
            <Form className="w-90 " onSubmit={(event) => event.preventDefault()}>
              <Row className="my-3" style={{display: !!selectedValue ? "none" : ""}}>
                <Col className="text-justify" sm={12} md={6}>
                  <Form.Check className="c-pointer" type="radio" name="customValue" checked={!isCustom} onChange={() => setIsCustom(false)} inline/>
                  <Form.Check.Label className="c-pointer" onClick={() => setIsCustom(false)}>Choose from catalog</Form.Check.Label>
                </Col>
                <Col className="text-justify" sm={12} md={6}>
                  <Form.Check className="c-pointer" type="radio" name="customValue" checked={isCustom} onChange={() => setIsCustom(true)} inline/>
                  <Form.Check.Label className="c-pointer" onClick={() => setIsCustom(true)}>Add your own</Form.Check.Label>
                </Col>
              </Row>
              <Row className="my-3">
                {!selectedValue && !isCustom && (
                  <Col className="text-justify">
                    <Form.Group>
                      <Typeahead
                        aria-describedby="defaulValueHelpBlock"
                        isInvalid={sameTitle}
                        id="defaultValuesSelector"
                        filterBy={filterByCallback}
                        onChange={setSelectedDefaultValue}
                        options={defaultValues}
                        labelKey={"title"}
                        placeholder="Start typing to see available values..."
                        selected={selectedDefaultValue}
                        renderMenuItemChildren={(option) => (
                          <div>
                            <b>{option.title}</b>
                            <div>
                              <small className="text-wrap value-description fw-lighter ">{option.description}</small>
                            </div>
                          </div>
                        )}
                      />
                      {sameTitle && (
                        <Form.Control.Feedback className="text-justify d-block helper-text" type="invalid">
                          You already have a value with the same title. Please choose a different value.
                        </Form.Control.Feedback>
                      )}
                      <Form.Text className="fw-light helper-text" id="defaulValueHelpBlock" muted>
                        Choose a value from our default values catalog.Just start typing what's on your mind. If you can't find the value you are looking for, you can add your own value.
                      </Form.Text>
                    </Form.Group>
                  </Col>
                )}

                {(selectedValue || isCustom) && (
                  <Col className="text-justify">
                    <Form.Control
                      type="text"
                      id="customTitle"
                      isInvalid={sameTitle}
                      aria-describedby="customTitleHelpBlock"
                      placeholder="Enter your custom value title..."
                      value={title}
                      onChange={(event) => setTitle(event.target.value)}
                      readOnly={!!selectedValue}
                    />
                    {sameTitle && (
                      <Form.Control.Feedback className="text-justify d-block helper-text" type="invalid">
                        You already have a value with the same title. Please use a different value title or update existing one.
                      </Form.Control.Feedback>
                    )}
                    <Form.Text className="fw-light helper-text" id="customTitleHelpBlock" muted>
                      Enter the title of the value you want to add, typically one word should be enough. Make sure that it reflects the essence of the value and your feelings about it.
                    </Form.Text>
                  </Col>
                )}
              </Row>
              <Row className="my-3">
                <Col className="text-justify">
                  <Form.Label id="colorLabel">Value colour</Form.Label>
                  <ColorPicker value={color} onChange={setColor} />

                  <Form.Text className="fw-light helper-text" id="colorHelpBlock" muted>
                    Value color helps you to distinguish it (and also it's goals and actions) from other values. Choose a color that you feel represents the value best.
                  </Form.Text>
                </Col>
              </Row>
              <Row className="my-3">
                <Col className="text-justify">
                  <Form.Label>Weight: <b>{weight}</b></Form.Label>
                  <Form.Range aria-describedby="weightHelpBlock" min={1} max={5} step={1} value={weight} onChange={(event) => setWeight(event.target.value)}/>
                  <Form.Text className="fw-light helper-text" id="weightHelpBlock" muted>
                    Weight indicates the importance or priority of the value to you, with a minimum of 1(less important) and a maximum of 5(more important).
                  </Form.Text>
                </Col>
              </Row>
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

export default ValueEditor;