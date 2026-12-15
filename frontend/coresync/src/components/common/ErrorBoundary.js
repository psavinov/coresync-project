import React from 'react';
import { useTranslation } from 'react-i18next';
import { useLocation } from 'react-router-dom';
import { reportError } from '../../util/errorReporter';

/** A lazy chunk that no longer exists: the tab is older than the last deploy. */
export function isStaleBuild(error) {
  const text = `${error?.name || ''} ${error?.message || ''}`;
  return /Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module|ChunkLoadError|Unable to preload CSS/i
    .test(text);
}

function Fallback({ error }) {
  const { t } = useTranslation('common');
  const stale = isStaleBuild(error);
  return (
    <div role="alert" className="container text-center" style={{ paddingTop: '160px', paddingBottom: '80px' }}>
      <h1 className="h2">{t(stale ? 'crash.stale_title' : 'crash.title')}</h1>
      <p>{t(stale ? 'crash.stale_body' : 'crash.body')}</p>
      <button type="button" className="btn btn-primary" onClick={() => window.location.reload()}>{t('crash.reload')}</button>
      {!stale && <p className="mt-3"><a href="/">{t('crash.home')}</a></p>}
    </div>
  );
}

class Boundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidUpdate(prev) {
    // Navigating away from a broken view recovers; a working view is never remounted.
    if (this.state.error && prev.resetKey !== this.props.resetKey) this.setState({ error: null });
  }

  componentDidCatch(error) {
    if (!isStaleBuild(error)) reportError(error);
  }

  render() {
    return this.state.error ? <Fallback error={this.state.error} /> : this.props.children;
  }
}

/**
 * BR-05: a render error shows a translated page with a way forward instead of a blank screen, and is reported to
 * /api/v1/client-errors. Navigating to another path clears the error, so the user recovers without a reload.
 */
export default function ErrorBoundary({ children }) {
  const { pathname } = useLocation();
  return <Boundary resetKey={pathname}>{children}</Boundary>;
}
