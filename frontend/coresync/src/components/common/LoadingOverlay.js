import { useTranslation } from 'react-i18next';
import Loader from './Loader';

/** The busy overlay of a dialog or editor while it saves: a centred core-and-orbit loader (DS-18) over its content. */
export default function LoadingOverlay() {
  const { t } = useTranslation('common');
  return (
    <div className="spinner-overlay d-flex">
      <Loader size={48} label={t('app.loading')} className="loading-spinner" />
    </div>
  );
}
