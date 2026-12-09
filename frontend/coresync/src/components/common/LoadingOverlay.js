import Spinner from 'react-bootstrap/Spinner';
import { useTranslation } from 'react-i18next';

/** The busy overlay of a dialog or editor while it saves: a centred spinner over its content. */
export default function LoadingOverlay() {
  const { t } = useTranslation('common');
  return (
    <div className="spinner-overlay d-flex">
      <Spinner animation="border" role="status" className="loading-spinner">
        <span className="visually-hidden">{t('app.loading')}</span>
      </Spinner>
    </div>
  );
}
