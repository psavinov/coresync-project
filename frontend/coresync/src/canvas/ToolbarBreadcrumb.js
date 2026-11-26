import Breadcrumb from 'react-bootstrap/Breadcrumb';
import styles from './canvas.module.css';

function ToolbarBreadcrumb({
  selectedValue, selectedGoal, openGoals, setSelectedValue, setSelectedGoal, setOpenGoals
}) {
  const goBackToValues = () => {
    setSelectedValue(null);
    setSelectedGoal(null);
    setOpenGoals(false);
  };

  return (
    <div className={`d-flex flex-row ${styles.toolbarBreadcrumb} mt-3 mb-1`}>
      <Breadcrumb label="Breadcrumb">
        <Breadcrumb.Item active={!selectedValue} onClick={() => {goBackToValues(); }}>Values</Breadcrumb.Item>
        {selectedValue && (
          <>
            <Breadcrumb.Item active={!selectedGoal && !openGoals} onClick={() => {setSelectedGoal(null); setOpenGoals(false);}}>{selectedValue.title}</Breadcrumb.Item>
            {selectedGoal && (
              <>
                <Breadcrumb.Item onClick={() => setSelectedGoal(null)}>Goals</Breadcrumb.Item>
                <Breadcrumb.Item active>{selectedGoal.title}</Breadcrumb.Item>
              </>
            )}

            {!selectedGoal && openGoals && (
              <Breadcrumb.Item active>Goals</Breadcrumb.Item>
            )}
          </>
        )}
      </Breadcrumb>
    </div>
  );
}

export default ToolbarBreadcrumb;