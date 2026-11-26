import { useState, useCallback, memo } from 'react';
import { useTranslation } from 'react-i18next';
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
import { useToast } from '../components/feedback/FeedbackProvider';


const ValueCard = memo(function ValueCard({value, selectedValue, setSelectedValue, updateValue, deleteValue, setOpenGoals, goalsCount, defaultValue, coordinates}) {
  const [openEditValue, setOpenEditValue] = useState(false);
  const { profile } = useAuth();
  const toast = useToast();
  const { t } = useTranslation('canvas');

  // Soft delete with Undo (I-04.06): no "are you sure?", the toast offers Undo for 10 s instead.
  const handleDelete = useCallback(() => {
    deleteValue(profile._id, value._id, profile.token, (response, undo) => {
      setSelectedValue(null);
      toast.undoable(t('value.deleted', { title: value.title }), undo);
    }, (error) => toast.error(error, t('value.delete_failed')));
  }, [value, profile, deleteValue, setSelectedValue, toast, t]);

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
    // Clicking anywhere on the card is a pointer shortcut; the title below is the keyboard way to select (I-04.21).
    // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-static-element-interactions
    <div
      className={`${styles.canvasValueNode} ${selectedValue && selectedValue?._id === value._id ? styles.selectedValue : ""}`}
      style={{ ...valueColorVars(value.color, theme), left: coordinates[0], top: coordinates[1]}}
      onClick={handleCardClick}
    >
      <div className={`${styles.canvasNodeTitle} ${styles.canvasNodeSelect}`} style={contrastStyle} title={value.title}
        aria-pressed={selectedValue?._id === value._id} {...clickable(() => setSelectedValue(value))}>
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
          {t('value.card.goals', { count: goalsCount || 0 })} <Icon name="arrow-out" className="open-goals-handler" style={contrastStyle} onMouseOver={iconMouseOverConstrastColor} onMouseOut={iconMouseOverConstrastColor} {...clickable(handleOpenGoals, t('value.card.show_goals', { title: value.title }))} />
        </div>
        <Row>
          <Col className="col-6">
            <div className={styles.canvasNodeWeight}>
            {value.weight}
            </div>
          </Col>
          <Col className={`d-flex align-items-end flex-row-reverse font-monospace ${styles.nodeActionsRow}`}>
            <OverlayTrigger delay={500} overlay={<Tooltip id={`${value._id}_delete_v_tt`}>{t('value.card.delete')}</Tooltip>}>
              <Icon name="trash" className={`${styles.nodeActionIcon} me-1 open-goals-handler`}
                style={actionColorStyle}
                {...clickable(handleDelete, t('value.card.delete_named', { title: value.title }))} />
            </OverlayTrigger>
            <OverlayTrigger delay={500} overlay={<Tooltip id={`${value._id}_edit_v_tt`}>{t('value.card.edit')}</Tooltip>}>
              <Icon name="edit" className={`${styles.nodeActionIcon} me-1 open-goals-handler`}
                style={actionColorStyle}
                {...clickable(handleOpenEditValue, t('value.card.edit_named', { title: value.title }))} />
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