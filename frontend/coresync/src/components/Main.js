import { useAuth } from '../context/AuthContext';
import { useState } from 'react';
import Signup from './Signup';
import Login from './Login';
import Reveal from './common/Reveal';

function Main ({ setOpenCanvas }) {
  const { profile, initializing, signup, login } = useAuth();
  const [openSignup, setOpenSignup] = useState(false);
  const [openLogin, setOpenLogin] = useState(false);

  return (
    <section id="main">
      <Reveal className="main-container" effect="zoom-in" delay={100}>
        <h1>Welcome to CoreSync</h1>
        <h2>Empowering personal growth through aligned goals, values, and purpose-driven action</h2>
        <button type="button" className="lnk btn btn-get-started" disabled={initializing} onClick={profile ? () => setOpenCanvas(true) : () => setOpenSignup(true)}>
          {profile && (<span>Keep Improving</span>)}
          {!profile && (<span>Get Started</span>)}
        </button>
      </Reveal>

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