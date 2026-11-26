import { useState, useCallback, memo } from 'react';
import { contrastColorStyle, iconMouseOverConstrastColor } from '../util/colorUtil';
import { Row, Col } from 'react-bootstrap';
import ValueEditor from './ValueEditor';
import OverlayTrigger from 'react-bootstrap/OverlayTrigger';
import Tooltip from 'react-bootstrap/Tooltip';
import { useAuth } from '../context/AuthContext';
import { clickable } from '../util/a11y';
import Icon from '../components/common/Icon';
import styles from './canvas.module.css';
import { useTheme } from '../theme/ThemeContext';
import { valueColorVars } from '../theme/valuePalette';
import { useConfirm, useToast } from '../components/feedback/FeedbackProvider';


const ValueCard = memo(function ValueCard({value, selectedValue, setSelectedValue, updateValue, deleteValue, setOpenGoals, goalsCount, defaultValue, coordinates}) {
  const [openEditValue, setOpenEditValue] = useState(false);
  const { profile } = useAuth();
  const confirm = useConfirm();
  const toast = useToast();

  const handleDelete = useCallback(async () => {
    const ok = await confirm({
      title: `Delete '${value.title}'?`,
      message: 'This value will be removed from your CoreSync.',
      confirmLabel: 'Delete',
      danger: true,
    });
    if (!ok) return;
    deleteValue(profile._id, value._id, profile.token, () => setSelectedValue(null),
      (error) => toast.error(error, 'An error occurred while deleting the value.'));
  }, [value, profile, deleteValue, setSelectedValue, confirm, toast]);

  const handleOpenEditValue = useCallback(() => {
    setOpenEditValue(true);
  }, []);

  const handleCloseEditValue = useCallback(() => {
    setOpenEditValue(false);
  }, []);

  const handleCardClick = useCallback((event) => {
    if (selectedValue?._id !== value._id && !event.target?.closest?.(".open-goals-handler")) {
      setSelectedValue(value);
    }
  }, [value, selectedValue, setSelectedValue]);

  const handleOpenGoals = useCallback(() => {
    setOpenGoals(true);
  }, [setOpenGoals]);

  const { resolved: theme } = useTheme();
  // Memoize contrast style to prevent recalculation
  const contrastStyle = contrastColorStyle(value);
  const actionColorStyle = {
    ...contrastColorStyle(value, "--action-color"),
    ...contrastColorStyle(contrastColorStyle(value), "--action-hover-color")
  };

  return (
    <div
      className={`${styles.canvasValueNode} ${selectedValue && selectedValue?._id === value._id ? styles.selectedValue : ""}`}
      style={{ ...valueColorVars(value.color, theme), left: coordinates[0], top: coordinates[1]}}
      onClick={handleCardClick}
    >
      <div className={styles.canvasNodeTitle} style={contrastStyle}>
        {value.title}

        {!value.custom && defaultValue && (
          <OverlayTrigger overlay={<Tooltip id={`${value._id}_tooltip`}>{defaultValue.description}</Tooltip>}>
            <Icon name="help" className="ms-1"
              style={contrastStyle} />
          </OverlayTrigger>
        )}
      </div>
      <div className={styles.canvasNodeBody}>
        <div className={styles.canvasNodeInnerText} style={contrastStyle}>
          {goalsCount || 0} goal(s) <Icon name="arrow-out" className="open-goals-handler" style={contrastStyle} onMouseOver={iconMouseOverConstrastColor} onMouseOut={iconMouseOverConstrastColor} {...clickable(handleOpenGoals, `Show goals for ${value.title}`)} />
        </div>
        <Row>
          <Col className="col-6">
            <div className={styles.canvasNodeWeight}>
            {value.weight}
            </div>
          </Col>
          <Col className={`d-flex align-items-end flex-row-reverse font-monospace ${styles.nodeActionsRow}`}>
            <OverlayTrigger delay={500} overlay={<Tooltip id={`${value._id}_delete_v_tt`}>Delete value</Tooltip>}>
              <Icon name="trash" className={`${styles.nodeActionIcon} me-1 open-goals-handler`}
                style={actionColorStyle}
                {...clickable(handleDelete, `Delete value ${value.title}`)} />
            </OverlayTrigger>
            <OverlayTrigger delay={500} overlay={<Tooltip id={`${value._id}_edit_v_tt`}>Edit value</Tooltip>}>
              <Icon name="edit" className={`${styles.nodeActionIcon} me-1 open-goals-handler`}
                style={actionColorStyle}
                {...clickable(handleOpenEditValue, `Edit value ${value.title}`)} />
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