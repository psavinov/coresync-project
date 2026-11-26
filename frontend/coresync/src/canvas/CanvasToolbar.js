import Dropdown from 'react-bootstrap/Dropdown';
import ToolbarBreadcrumb from './ToolbarBreadcrumb';
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import 'react-bootstrap-typeahead/css/Typeahead.css';
import ValueEditor from './ValueEditor';
import GoalEditor from './GoalEditor';
import Button from 'react-bootstrap/Button';
import ReportDisplay from './ReportDisplay';
import Icon from '../components/common/Icon';
import styles from './canvas.module.css';

function CanvasToolbar({
    selectedValue, selectedGoal, setOpenGoals, openGoals,
    setSelectedValue, setSelectedGoal, values, addValue,
    goals, addGoal, updateGoal, reportOpen, onReportOpenChange, addRequest,
  }) {
  const { t } = useTranslation('canvas');
  const [openValueModal, setOpenValueModal] = useState(false);
  const [openGoalModal, setOpenGoalModal] = useState(false);
  const [parentGoalId, setParentGoalId] = useState(null);
  const [localOpenReport, setLocalOpenReport] = useState(false);
  // Controlled by the /app/report route when rendered under the router (I-04.01).
  const openReport = onReportOpenChange ? !!reportOpen : localOpenReport;
  const setOpenReport = onReportOpenChange || setLocalOpenReport;

  const handleAddChild = () => {
    setParentGoalId(selectedGoal._id);
    setOpenGoalModal(true);
  };

  const handleAdd = () => {
    setParentGoalId(null);
    setOpenGoalModal(true);
  };

  // The mobile floating "+" (I-04.02) asks for an editor: a value on the grid, a goal or child goal under a value.
  useEffect(() => {
    if (!addRequest) return;
    if (addRequest.kind === 'value' || !selectedValue) setOpenValueModal(true);
    else if (addRequest.kind === 'child' && selectedGoal) {
      setParentGoalId(selectedGoal._id);
      setOpenGoalModal(true);
    } else {
      setParentGoalId(null);
      setOpenGoalModal(true);
    }
    // Only a new request opens an editor, not a selection change.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [addRequest]);

  return (
    <div className={`${styles.canvasToolbar} d-flex flex-column fixed-top py-2 w-100`}>
      <div className="d-flex flex-row">

          <Dropdown className="ms-2">
            <Dropdown.Toggle variant="light" id="dropdown-basic" className={styles.toolbarButton}>
              <div className={`${styles.toolbarButtonText} align-text-bottom d-inline-block text-truncate`}>{t('toolbar.add_menu')}</div>
            </Dropdown.Toggle>

            <Dropdown.Menu>
              <Dropdown.Item onClick={() => setOpenValueModal(true)}><Icon name="heart" filled className="me-2" />{t('toolbar.add_value')}</Dropdown.Item>
              {selectedValue && (
                <>
                {!openGoals && (
                  <Dropdown.Item onClick={() => setOpenGoals(true)}><Icon name="goals" className="me-2" />{t('toolbar.show_goals')}</Dropdown.Item>
                )}

                {openGoals && (
                  <>
                    <Dropdown.Item onClick={() => handleAdd()}><Icon name="flag" filled className="me-2" />{t('toolbar.add_goal')}</Dropdown.Item>
                    {
                      selectedGoal && (
                        <>
                          <Dropdown.Item onClick={() => handleAddChild()}><Icon name="sub-goal" className="me-2" />{t('toolbar.add_sub_goal')}</Dropdown.Item>
                        </>
                      )
                    }
                  </>
                )}
                </>
              )}
            </Dropdown.Menu>
          </Dropdown>
          <Button className="ms-2 text-truncate" variant="success" onClick={() => setOpenReport(true)}>
            <Icon name="report" className="me-2" />{t('toolbar.report')}
          </Button>
      </div>


      <ToolbarBreadcrumb selectedValue={selectedValue} selectedGoal={selectedGoal} openGoals={openGoals} setSelectedValue={setSelectedValue} setSelectedGoal={setSelectedGoal} setOpenGoals={setOpenGoals} />

      {openValueModal && (
        <ValueEditor
          setOpen={setOpenValueModal}
          currentValues={values}
          addValue={addValue}
          setSelectedValue={(newSelectedValue) => {
            setSelectedValue(newSelectedValue);
            setOpenGoals(false);
          }}
        />
      )}

      {openGoalModal && (
        <GoalEditor
          value={selectedValue}
          setOpen={setOpenGoalModal}
          currentGoals={goals}
          addGoal={addGoal}
          updateGoal={updateGoal}
          selectedGoal={null}
          setSelectedGoal={setSelectedGoal}
          parentGoalId={parentGoalId}
        />
      )}

      {openReport && (
        <ReportDisplay
          setOpen={setOpenReport}
        />
      )}
    </div>
  )
}

export default CanvasToolbar;