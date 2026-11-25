import Dropdown from 'react-bootstrap/Dropdown';
import ToolbarBreadcrumb from './ToolbarBreadcrumb';
import { useState } from 'react';
import 'react-bootstrap-typeahead/css/Typeahead.css';
import ValueEditor from './ValueEditor';
import GoalEditor from './GoalEditor';
import Button from 'react-bootstrap/Button';
import ReportDisplay from './ReportDisplay';
import Icon from '../components/common/Icon';

function CanvasToolbar({
    selectedValue, selectedGoal, setOpenGoals, openGoals,
    setSelectedValue, setSelectedGoal, values, addValue,
    goals, addGoal, updateGoal
  }) {
  const [openValueModal, setOpenValueModal] = useState(false);
  const [openGoalModal, setOpenGoalModal] = useState(false);
  const [parentGoalId, setParentGoalId] = useState(null);
  const [openReport, setOpenReport] = useState(false);

  const handleAddChild = () => {
    setParentGoalId(selectedGoal._id);
    setOpenGoalModal(true);
  };

  const handleAdd = () => {
    setParentGoalId(null);
    setOpenGoalModal(true);
  };

  return (
    <div className="canvas-toolbar d-flex flex-column fixed-top py-2 w-100">
      <div className="d-flex flex-row">

          <Dropdown className="ms-2">
            <Dropdown.Toggle variant="light" id="dropdown-basic" className="toolbar-button">
              <div className="toolbar-button-text align-text-bottom d-inline-block text-truncate">Actions...</div>
            </Dropdown.Toggle>

            <Dropdown.Menu>
              <Dropdown.Item onClick={() => setOpenValueModal(true)}><Icon name="heart" filled className="me-2" />Add value</Dropdown.Item>
              {selectedValue && (
                <>
                {!openGoals && (
                  <Dropdown.Item onClick={() => setOpenGoals(true)}><Icon name="goals" className="me-2" />Show goals</Dropdown.Item>
                )}

                {openGoals && (
                  <>
                    <Dropdown.Item onClick={() => handleAdd()}><Icon name="flag" filled className="me-2" />Add goal</Dropdown.Item>
                    {
                      selectedGoal && (
                        <>
                          <Dropdown.Item onClick={() => handleAddChild()}><Icon name="sub-goal" className="me-2" />Add child goal</Dropdown.Item>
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
            <Icon name="report" className="me-2" />My CoreSync Report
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