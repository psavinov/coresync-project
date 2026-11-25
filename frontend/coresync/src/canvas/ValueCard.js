import { useState, useCallback, memo } from 'react';
import { contrastColorStyle, iconMouseOverConstrastColor } from '../util/colorUtil';
import { Row, Col } from 'react-bootstrap';
import ValueEditor from './ValueEditor';
import OverlayTrigger from 'react-bootstrap/OverlayTrigger';
import Tooltip from 'react-bootstrap/Tooltip';
import { useAuth } from '../context/AuthContext';
import { clickable } from '../util/a11y';


const ValueCard = memo(function ValueCard({value, selectedValue, setSelectedValue, updateValue, deleteValue, setOpenGoals, goalsCount, defaultValue, coordinates}) {
  const [openEditValue, setOpenEditValue] = useState(false);
  const { profile } = useAuth();

  const handleDelete = useCallback(() => {
    if (window.confirm(`Are you sure you want to delete '${value.title}' value?`)) {
      deleteValue(profile._id, value._id, profile.token, () => setSelectedValue(null), (error) => {
        window.alert(error.message || "An error occurred while deleting the value.");
      });
    }
  }, [value, profile, deleteValue, setSelectedValue]);

  const handleOpenEditValue = useCallback(() => {
    setOpenEditValue(true);
  }, []);

  const handleCloseEditValue = useCallback(() => {
    setOpenEditValue(false);
  }, []);

  const handleCardClick = useCallback((event) => {
    if (selectedValue?._id !== value._id && !event.target?.classList?.contains("open-goals-handler")) {
      setSelectedValue(value);
    }
  }, [value, selectedValue, setSelectedValue]);

  const handleOpenGoals = useCallback(() => {
    setOpenGoals(true);
  }, [setOpenGoals]);

  // Memoize contrast style to prevent recalculation
  const contrastStyle = contrastColorStyle(value);
  const actionColorStyle = {
    ...contrastColorStyle(value, "--action-color"),
    ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
  };

  return (
    <div
      className={`canvas-value-node ${selectedValue && selectedValue?._id === value._id ? "selected-value" : ""}`}
      style={{ background: value.color, left: coordinates[0], top: coordinates[1]}}
      onClick={handleCardClick}
    >
      <div className="canvas-node-title" style={contrastStyle}>
        {value.title}

        {!value.custom && defaultValue && (
          <OverlayTrigger overlay={<Tooltip id={`${value._id}_tooltip`}>{defaultValue.description}</Tooltip>}>
            <i
              className="ms-1 bi bi-question-circle"
              style={contrastStyle}
            ></i>
          </OverlayTrigger>
        )}
      </div>
      <div className="canvas-node-body">
        <div className="canvas-node-inner-text" style={contrastStyle}>
          {goalsCount || 0} goal(s) <i className="bi bi-box-arrow-in-up-right open-goals-handler" style={contrastStyle} onMouseOver={iconMouseOverConstrastColor} onMouseOut={iconMouseOverConstrastColor} {...clickable(handleOpenGoals, `Show goals for ${value.title}`)}></i>
        </div>
        <Row>
          <Col className="col-6">
            <div className="canvas-node-weight">
            {value.weight}
            </div>
          </Col>
          <Col className="d-flex align-items-end flex-row-reverse font-monospace node-actions-row">
            <OverlayTrigger delay={500} overlay={<Tooltip id={`${value._id}_delete_v_tt`}>Delete value</Tooltip>}>
              <i
                className="bi bi-trash-fill node-action-icon me-1 open-goals-handler"
                style={actionColorStyle}
                {...clickable(handleDelete, `Delete value ${value.title}`)}
              ></i>
            </OverlayTrigger>
            <OverlayTrigger delay={500} overlay={<Tooltip id={`${value._id}_edit_v_tt`}>Edit value</Tooltip>}>
              <i
                className="bi bi-pencil-fill node-action-icon me-1 open-goals-handler"
                style={actionColorStyle}
                {...clickable(handleOpenEditValue, `Edit value ${value.title}`)}></i>
            </OverlayTrigger>

          </Col>
        </Row>

        {openEditValue && (
          <ValueEditor setOpen={handleCloseEditValue} selectedValue={value} updateValue={updateValue} currentValues={[]} setSelectedValue={setSelectedValue}/>
        )}

      </div>
    </div>
  );
});

export default ValueCard;