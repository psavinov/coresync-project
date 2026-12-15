import React from 'react';
import ReactDOM from 'react-dom/client';
import './styles/fonts.css';            // self-hosted Inter Variable, Latin + Cyrillic (I-09.09)
import './styles/bootstrap.scss';       // Bootstrap from npm, themed (I-09.05)
import './styles/tokens.css';           // design tokens (I-09.01)
import './styles/base.css';             // element defaults, focus ring, forced colours, reduced motion (I-09.04)
import './styles/vendor.css';           // overrides of library-rendered classes (modals, day picker)
import './styles/utilities.css';        // the few app-wide utilities; component styles live in X.module.css (I-09.07)
import App from './App';
import { installErrorReporter } from './util/errorReporter';
import { installWebVitals } from './util/webVitals';
import { registerServiceWorker } from './util/serviceWorker';
import { applyStoredMotion } from './util/motion';
import { installStaleBuildReload } from './util/staleBuild';

applyStoredMotion();   // Settings › Appearance › Reduce motion (I-09.21), before the first paint of the app

// Uncaught errors go to /api/v1/client-errors (plans/11 I-12.12); not in `vite` dev.
if (import.meta.env.PROD) installErrorReporter();
// Web vitals (OB-22): only with the analytics cookie choice, sampled; the library loads after consent.
if (import.meta.env.PROD) installWebVitals();
installStaleBuildReload();   // BR-05: a tab older than the last deploy reloads once instead of breaking
registerServiceWorker();   // I-04.24: installable, read-only Today offline (production only)

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
