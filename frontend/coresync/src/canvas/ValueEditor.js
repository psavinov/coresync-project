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
import { useTranslation } from "react-i18next";
import Icon from '../components/common/Icon';

function ValueEditor({selectedValue, setOpen, currentValues, addValue, setSelectedValue, updateValue}) {
  const { profile } = useAuth();

  const { t } = useTranslation('canvas');
  const { t: tc } = useTranslation();
  const [isCustom, setIsCustom] = useState(false);
  const [loading, setLoading] = useState(false);
  const [color, setColor] = useState(selectedValue?.color || '#ffffff');
  const [weight, setWeight] = useState(selectedValue?.weight || 1);
  const [errorMessage, setErrorMessage] = useState("");
  const [serverErrors, setServerErrors] = useState({});
  // Field-level problems go next to the inputs; anything else goes to the alert at the top.
  const showSaveError = (error, fallback) => {
    if (error?.fields && Object.keys(error.fields).length) setServerErrors(error.fields);
    else setErrorMessage(error?.message || fallback);
  };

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
      custom: isCustom,
      // I-03.07: link catalogue picks to their template (the alias marks template-backed entries).
      ...(!isCustom && selectedDefaultValue[0]?.template_key ? { template_key: selectedDefaultValue[0].template_key } : {}),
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
          showSaveError(error, t('value.editor.update_failed'))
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
        showSaveError(error, t('value.editor.create_failed'))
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
        setErrorMessage(error.message || t('value.editor.catalog_failed'))
      }
    );
  }, [t]);   // the catalogue will be per language (plans/03)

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
    problems.push({ field: titleField, immediate: true, message: t('value.editor.duplicate') });
  } else if (!title.trim()) {
    problems.push({ field: titleField, message: isCustom ? t('value.editor.title_required') : t('value.editor.catalog_required') });
  }
  useEffect(() => { setServerErrors({}); }, [title, weight]);
  // I-01.11: server VALIDATION_ERROR fields show next to their inputs (cleared when the user edits).
  if (serverErrors.title && !problems.length) problems.push({ field: titleField, immediate: true, message: serverErrors.title });
  if (serverErrors.weight) problems.push({ field: 'value-weight', immediate: true, message: serverErrors.weight });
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
            <span className="visually-hidden">{tc('app.loading')}</span>
          </Spinner>
        </div>
      )}
      <Modal.Header closeButton={!loading} onHide={() => setOpen(false)}>
        <Modal.Title as="h2" id="value-editor-title" className="h4">{title || t('value.editor.title_new')}</Modal.Title>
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
                <Form.Check className="c-pointer" type="radio" name="customValue" id="value-source-catalog" label={t('value.editor.source_catalog')}
                  checked={!isCustom} onChange={() => setIsCustom(false)} inline/>
              </Col>
              <Col className="text-justify" sm={12} md={6}>
                <Form.Check className="c-pointer" type="radio" name="customValue" id="value-source-custom" label={t('value.editor.source_custom')}
                  checked={isCustom} onChange={() => setIsCustom(true)} inline/>
              </Col>
            </Row>
            <Row className="my-3">
              {!selectedValue && !isCustom && (
                <Col className="text-justify">
                  <Form.Group>
                    <Form.Label htmlFor="defaultValuesInput">{t('value.editor.field')}</Form.Label>
                    <Typeahead
                      inputProps={{ id: 'defaultValuesInput', ...validation.fieldProps('defaultValuesInput', 'defaulValueHelpBlock') }}
                      isInvalid={validation.invalid('defaultValuesInput')}
                      id="defaultValuesSelector"
                      filterBy={filterByCallback}
                      onChange={setSelectedDefaultValue}
                      options={defaultValues}
                      labelKey={"title"}
                      placeholder={t('value.editor.catalog_placeholder')}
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
                    <FieldHelp id="defaulValueHelpBlock">{t('value.editor.catalog_help')}</FieldHelp>
                  </Form.Group>
                </Col>
              )}

              {(selectedValue || isCustom) && (
                <Col className="text-justify">
                  <Form.Label htmlFor="customTitle">{t('value.editor.field')}</Form.Label>
                  <Form.Control
                    type="text"
                    id="customTitle"
                    isInvalid={validation.invalid('customTitle')}
                    {...validation.fieldProps('customTitle', 'customTitleHelpBlock')}
                    placeholder={t('value.editor.custom_placeholder')}
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    readOnly={!!selectedValue}
                  />
                  <FieldError id={validation.errorId('customTitle')}>{validation.messageFor('customTitle')}</FieldError>
                  <FieldHelp id="customTitleHelpBlock">{t('value.editor.custom_help')}</FieldHelp>
                </Col>
              )}
            </Row>
            <Row className="my-3">
              <Col className="text-justify">
                <Form.Label id="colorLabel">{t('value.editor.colour')}</Form.Label>
                <ColorPicker value={color} onChange={setColor} />

                <FieldHelp id="colorHelpBlock">{t('value.editor.colour_help')}</FieldHelp>
              </Col>
            </Row>
            <Row className="my-3">
              <Col className="text-justify">
                <Form.Label htmlFor="value-weight">{t('importance.label', { value: weight })}</Form.Label>
                <Form.Range id="value-weight" {...validation.fieldProps('value-weight', 'weightHelpBlock')} min={1} max={5} step={1} value={weight} onChange={(event) => setWeight(event.target.value)}/>
                    <FieldError id={validation.errorId('value-weight')}>{validation.messageFor('value-weight')}</FieldError>
                <FieldHelp id="weightHelpBlock">{t('importance.help')}</FieldHelp>
              </Col>
            </Row>
          </Form>
        </div>

      </Modal.Body>
      <Modal.Footer>
        <Button variant="secondary" onClick={() => setOpen(false)} disabled={loading}>{tc('action.close')}</Button>
        <Button variant="primary" onClick={handleSave} disabled={loading}>{tc('action.save')}</Button>
      </Modal.Footer>
    </EditorSurface>
  );
}

export default ValueEditor;