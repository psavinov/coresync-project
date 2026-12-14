import { useAuth } from '../context/AuthContext';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import Signup from './Signup';
import Login from './Login';
import styles from '../landing/landing.module.css';
import Hero from '../landing/Hero';

function Main ({ setOpenCanvas }) {
  const { profile, initializing, signup, login } = useAuth();
  const { t } = useTranslation('landing');
  const [openSignup, setOpenSignup] = useState(false);
  const [openLogin, setOpenLogin] = useState(false);

  return (
    <section id="main" className={styles.main}>
      <Hero />
      {/* I-04.26: above the fold, so no scroll-in reveal (an invisible hero delays the largest paint) */}
      <div className={styles.mainContainer}>
        <h1>{t('hero.title')}</h1>
        <h2>{t('hero.subtitle')}</h2>
        <button type="button" className={`lnk btn ${styles.btnGetStarted}`} disabled={initializing} onClick={profile ? () => setOpenCanvas(true) : () => setOpenSignup(true)}>
          <span>{profile ? t('hero.cta_signed_in') : t('hero.cta')}</span>
        </button>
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