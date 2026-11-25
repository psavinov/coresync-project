import React from 'react';
import Icon, { ICONS } from '../components/common/Icon';
import { CUSTOM_ICONS } from '.';

const SIZES = [16, 20, 24];
const LUCIDE_NEIGHBOURS = ['heart', 'flag', 'check', 'calendar', 'bell', 'sparkles'];

function Grid({ names }) {
  return (
    <table className="table table-sm w-auto mb-4">
      <tbody>
        {names.map((name) => (
          <tr key={name}>
            <th scope="row" className="pe-4 fw-normal font-monospace">{name}</th>
            {SIZES.map((size) => (
              <td key={size} className="px-3"><Icon name={name} size={size} /></td>
            ))}
            <td className="px-3"><Icon name={name} size={24} filled={name === 'targets-ladder'} level={2} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/**
 * Dev-only icon review page (I-09.11): open the app with `#icons` in `npm run dev`.
 * Custom CoreSync icons beside Lucide at 16/20/24 px, in light and dark.
 */
export default function IconPreview() {
  const custom = Object.keys(CUSTOM_ICONS);
  const neighbours = LUCIDE_NEIGHBOURS.filter((name) => name in ICONS);
  return (
    <main className="container py-5" style={{ marginTop: '90px' }}>
      <h1 className="h3">Icon preview</h1>
      <div className="row">
        {['light', 'dark'].map((theme) => (
          <section key={theme} data-bs-theme={theme} className="col-md-6 p-4" style={{ background: 'var(--cs-surface)', color: 'var(--cs-text)' }}>
            <h2 className="h5 text-capitalize">{theme}</h2>
            <h3 className="h6">CoreSync</h3>
            <Grid names={custom} />
            <h3 className="h6">Lucide (for comparison)</h3>
            <Grid names={neighbours} />
          </section>
        ))}
      </div>
    </main>
  );
}
