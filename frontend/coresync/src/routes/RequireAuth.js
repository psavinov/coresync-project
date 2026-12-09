import React from 'react';
import { useTranslation } from 'react-i18next';
import { Navigate, useLocation } from 'react-router-dom';
import Skeleton from '../components/common/Skeleton';
import { useAuth } from '../context/AuthContext';

/** Guards /app/* and /settings/* (I-04.01): waits for session restore, else back to the landing page with login open. */
export default function RequireAuth({ children }) {
  const { t } = useTranslation('common');
  const { profile, initializing } = useAuth();
  const location = useLocation();
  if (initializing) {
    return <Skeleton kind="grid" label={t('app.loading')} />;   // I-04.16: no full-screen spinner
  }
  if (!profile) return <Navigate to="/" replace state={{ login: true, from: location.pathname }} />;
  return children;
}
