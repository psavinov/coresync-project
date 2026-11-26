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
import EditorSurface from "../components/common/EditorSurface";
import FieldHelp from "../components/common/FieldHelp";
import { ErrorSummary, FieldError, useFieldErrors } from "../components/common/FormErrors";
import Icon from '../components/common/Icon';

function ValueEditor({selectedValue, setOpen, currentValues, addValue, setSelectedValue, updateValue}) {
  const { profile } = useAuth();

  const [isCustom, setIsCustom] = useState(false);
  const [loading, setLoading] = useState(false);
  const [color, setColor] = useState(selectedValue?.color || '#ffffff');
  const [weight, setWeight] = useState(selectedValue?.weight || 1);
  const [errorMessage, setErrorMessage] = useState("");

  const handleSave = () => {
    if (!validation.validate()) return;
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

  // I-04.12: inline validation. The title field is the catalogue search or the custom title input.
  const titleField = (selectedValue || isCustom) ? 'customTitle' : 'defaultValuesInput';
  const problems = [];
  if (sameTitle) {
    problems.push({ field: titleField, immediate: true, message: (selectedValue || isCustom)
      ? 'You already have a value with the same title. Please use a different value title or update existing one.'
      : 'You already have a value with the same title. Please choose a different value.' });
  } else if (!title.trim()) {
    problems.push({ field: titleField, message: isCustom ? 'Enter a title for your value.' : 'Choose a value from the catalogue.' });
  }
  const validation = useFieldErrors(problems);

  const filterByCallback = (option, props) => {
    return option.title.toLowerCase().indexOf(props.text.toLowerCase()) !== -1 ||
      option.description.toLowerCase().indexOf(props.text.toLowerCase()) !== -1;
  };

  return (
    <EditorSurface className="value-modal" onClose={loading ? undefined : () => setOpen(false)} labelledBy="value-editor-title">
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
        <ErrorSummary problems={validation.summary} />
        {errorMessage && (
          <Alert variant="danger" onClose={() => setErrorMessage('')} dismissible>
              <Icon name="frown" className="me-2" /><b>{errorMessage}</b>
          </Alert>
        )}
        <div className="d-flex justify-content-center">
          <Form className="w-90 " onSubmit={(event) => event.preventDefault()}>
            <Row className="my-3" style={{display: !!selectedValue ? "none" : ""}}>
              <Col className="text-justify" sm={12} md={6}>
                <Form.Check className="c-pointer" type="radio" name="customValue" id="value-source-catalog" label="Choose from catalog"
                  checked={!isCustom} onChange={() => setIsCustom(false)} inline/>
              </Col>
              <Col className="text-justify" sm={12} md={6}>
                <Form.Check className="c-pointer" type="radio" name="customValue" id="value-source-custom" label="Add your own"
                  checked={isCustom} onChange={() => setIsCustom(true)} inline/>
              </Col>
            </Row>
            <Row className="my-3">
              {!selectedValue && !isCustom && (
                <Col className="text-justify">
                  <Form.Group>
                    <Form.Label htmlFor="defaultValuesInput">Value</Form.Label>
                    <Typeahead
                      inputProps={{ id: 'defaultValuesInput', ...validation.fieldProps('defaultValuesInput', 'defaulValueHelpBlock') }}
                      isInvalid={validation.invalid('defaultValuesInput')}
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
                    <FieldError id={validation.errorId('defaultValuesInput')}>{validation.messageFor('defaultValuesInput')}</FieldError>
                    <FieldHelp id="defaulValueHelpBlock">
                      Choose a value from our default values catalog.Just start typing what's on your mind. If you can't find the value you are looking for, you can add your own value.
                    </FieldHelp>
                  </Form.Group>
                </Col>
              )}

              {(selectedValue || isCustom) && (
                <Col className="text-justify">
                  <Form.Label htmlFor="customTitle">Value</Form.Label>
                  <Form.Control
                    type="text"
                    id="customTitle"
                    isInvalid={validation.invalid('customTitle')}
                    {...validation.fieldProps('customTitle', 'customTitleHelpBlock')}
                    placeholder="Enter your custom value title..."
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    readOnly={!!selectedValue}
                  />
                  <FieldError id={validation.errorId('customTitle')}>{validation.messageFor('customTitle')}</FieldError>
                  <FieldHelp id="customTitleHelpBlock">
                    Enter the title of the value you want to add, typically one word should be enough. Make sure that it reflects the essence of the value and your feelings about it.
                  </FieldHelp>
                </Col>
              )}
            </Row>
            <Row className="my-3">
              <Col className="text-justify">
                <Form.Label id="colorLabel">Value colour</Form.Label>
                <ColorPicker value={color} onChange={setColor} />

                <FieldHelp id="colorHelpBlock">
                  Value color helps you to distinguish it (and also it's goals and actions) from other values. Choose a color that you feel represents the value best.
                </FieldHelp>
              </Col>
            </Row>
            <Row className="my-3">
              <Col className="text-justify">
                <Form.Label htmlFor="value-weight">Weight: <b>{weight}</b></Form.Label>
                <Form.Range id="value-weight" aria-describedby="weightHelpBlock" min={1} max={5} step={1} value={weight} onChange={(event) => setWeight(event.target.value)}/>
                <FieldHelp id="weightHelpBlock">
                  Weight indicates the importance or priority of the value to you, with a minimum of 1(less important) and a maximum of 5(more important).
                </FieldHelp>
              </Col>
            </Row>
          </Form>
        </div>

      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={() => setOpen(false)} disabled={loading}>Close</Button>
        <Button variant="primary" onClick={handleSave} disabled={loading}>Save</Button>
      </Modal.Footer>
    </EditorSurface>
  );
}

export default ValueEditor;