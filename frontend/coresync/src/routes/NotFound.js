import React from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';

/** 404 page; rendered inside the app's <main> (I-04.03). */
export default function NotFound() {
  const { t } = useTranslation('common');
  return (
    <div className="container text-center" style={{ paddingTop: '160px', paddingBottom: '80px' }}>
      <h1 className="h2">{t('not_found.title')}</h1>
      <p>{t('not_found.body')}</p>
      <Link to="/" className="btn btn-primary">{t('not_found.home_link')}</Link>
    </div>
  );
}
