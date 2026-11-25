import React from 'react';

/**
 * CoreSync logo (plans/09 §9.5). `full` is the two-colour artwork; `mono` paints `logo-mono.svg` with the
 * current text colour through a CSS mask, so it works on the dark header, hero photos and in dark mode.
 */
export default function Logo({ variant = 'full', label = 'CoreSync', className = '', style }) {
  if (variant === 'mono') {
    return <span role="img" aria-label={label} className={`cs-logo cs-logo-mono ${className}`.trim()} style={style} />;
  }
  return <img src="/brand/logo.svg" alt={label} className={`cs-logo ${className}`.trim()} style={style} />;
}
