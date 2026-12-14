import { useAuth } from '../context/AuthContext';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Signup from './Signup';
import Login from './Login';
import styles from '../landing/landing.module.css';
import Hero from '../landing/Hero';

function Main ({ setOpenCanvas }) {
  const { profile, initializing, signup, login } = useAuth();
  const { t } = useTranslation(['landing', 'auth']);
  const [openSignup, setOpenSignup] = useState(false);
  const [openLogin, setOpenLogin] = useState(false);

  return (
    <section id="main" className={styles.main}>
      <Hero />
      {/* I-04.26: above the fold, so no scroll-in reveal (an invisible hero delays the largest paint) */}
      <div className={styles.mainContainer}>
        <h1>{t('hero.title')}</h1>
        <h2>{t('hero.subtitle')}</h2>
        {/* DS-17 / D7: the page's one Dawn element; a quiet "Log in" beside it so phones see both above the fold (F6) */}
        <div className={styles.heroActions}>
          <button type="button" className="btn btn-dawn btn-lg" disabled={initializing} onClick={profile ? () => setOpenCanvas(true) : () => setOpenSignup(true)}>
            {profile ? t('hero.cta_signed_in') : t('hero.cta')}
          </button>
          {!profile && (
            <button type="button" className={`btn btn-link btn-lg ${styles.heroLogin}`} disabled={initializing} onClick={() => setOpenLogin(true)}>
              {t('auth:login.open')}
            </button>
          )}
        </div>
      </div>

      {(!profile && openSignup) && (
        <Signup setOpenSignup={(isSignup, isLogin) => {
          setOpenSignup(isSignup);
          setOpenLogin(isLogin);
        }} signup={signup} />
      )}

      {(!profile && openLogin) && (
        <Login setOpenLogin={(isLogin, isSignup) => {
          setOpenLogin(isLogin);
          setOpenSignup(isSignup);
        }} login={login} />
      )}
    </section>
  );
}

export default Main;