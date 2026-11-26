import Breadcrumb from 'react-bootstrap/Breadcrumb';
import { useTranslation } from 'react-i18next';
import styles from './canvas.module.css';

function ToolbarBreadcrumb({
  selectedValue, selectedGoal, openGoals, setSelectedValue, setSelectedGoal, setOpenGoals
}) {
  const { t } = useTranslation('canvas');
  const { t: tc } = useTranslation();
  const goBackToValues = () => {
    setSelectedValue(null);
    setSelectedGoal(null);
    setOpenGoals(false);
  };

  return (
    <div className={`d-flex flex-row ${styles.toolbarBreadcrumb} mt-3 mb-1`}>
      <Breadcrumb label={tc('nav.breadcrumb')}>
        <Breadcrumb.Item active={!selectedValue} onClick={() => {goBackToValues(); }}>{t('breadcrumb.values')}</Breadcrumb.Item>
        {selectedValue && (
          <>
            <Breadcrumb.Item active={!selectedGoal && !openGoals} onClick={() => {setSelectedGoal(null); setOpenGoals(false);}}>{selectedValue.title}</Breadcrumb.Item>
            {selectedGoal && (
              <>
                <Breadcrumb.Item onClick={() => setSelectedGoal(null)}>{t('breadcrumb.goals')}</Breadcrumb.Item>
                <Breadcrumb.Item active>{selectedGoal.title}</Breadcrumb.Item>
              </>
            )}

            {!selectedGoal && openGoals && (
              <Breadcrumb.Item active>{t('breadcrumb.goals')}</Breadcrumb.Item>
            )}
          </>
        )}
      </Breadcrumb>
    </div>
  );
}

export default ToolbarBreadcrumb;