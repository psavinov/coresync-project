import React from 'react';
import ReactDOM from 'react-dom/client';
import './styles/fonts.css';            // self-hosted Inter Variable, Latin + Cyrillic (I-09.09)
import './styles/bootstrap.scss';       // Bootstrap from npm, themed (I-09.05)
import './styles/tokens.css';           // design tokens (I-09.01)
import './styles/base.css';             // focus ring, forced colours, reduced motion (I-09.04)
import './styles/legacy/style.css';     // template + app styles, moved here from public/ so the cascade order stays
import './styles/legacy/index.css';     // fixed (Bootstrap < tokens < legacy); replaced by CSS Modules in I-09.07
import App from './App';
import { installErrorReporter } from './util/errorReporter';

// Uncaught errors go to /api/v1/client-errors (plans/11 I-12.12); not in `vite` dev.
if (import.meta.env.PROD) installErrorReporter();

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
