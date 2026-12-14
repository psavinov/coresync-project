import { useEffect, useRef, useState } from 'react';
import Alert from 'react-bootstrap/Alert';
import Button from 'react-bootstrap/Button';
import Form from 'react-bootstrap/Form';
import Nav from 'react-bootstrap/Nav';
import Spinner from 'react-bootstrap/Spinner';
import Icon, { ICONS } from '../components/common/Icon';
import Skeleton from '../components/common/Skeleton';
import FieldHelp from '../components/common/FieldHelp';
import { FieldError } from '../components/common/FormErrors';
import { contrastRatio } from '../styles/contrast';
import { VALUE_PALETTE } from '../styles/palette';
import { accentFor, valueColorVars } from '../theme/valuePalette';
import { useTheme } from '../theme/ThemeContext';
import Chip from '../components/common/Chip';
import TargetBar from '../components/progress/TargetBar';
import ProgressRing from '../components/progress/ProgressRing';
import ScoreDial from '../components/progress/ScoreDial';
import styles from './DesignGallery.module.css';
import Notice from '../components/common/Notice';
import EmptyState from '../components/common/EmptyState';
import Illustration, { ILLUSTRATIONS } from '../illustrations/Illustration';
import Loader from '../components/common/Loader';
import OrbitDivider from '../components/common/OrbitDivider';
import { HintCallout } from '../hints/Hint';
import { HINTS } from '../hints/registry';

/**
 * Design gallery (DS-09): every token, component and state on one page, in the active theme, so DS-10…DS-14 change
 * one place and see every state. Dev server and builds made with VITE_DESIGN_GALLERY=1 only (the visual suite);
 * production builds drop it (scripts/check-no-pseudo.mjs fails the build if the marker below leaks).
 * Open http://localhost:3000/dev/design; `?theme=light|dark` forces a theme for the page.
 */
export const GALLERY_MARKER = 'cs-design-gallery';

const RAMPS = ['core', 'dawn', 'sync', 'ink'];
const STEPS = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950];
// [token, background it's checked on]
const SEMANTIC = [
  ['text', 'surface'], ['text-muted', 'surface'], ['primary', 'surface'], ['primary-hover', 'surface'],
  ['on-primary', 'primary'], ['primary', 'primary-subtle'], ['dawn-text', 'surface'], ['on-accent', 'dawn'],
  ['sync-text', 'surface'], ['success', 'surface'], ['danger', 'surface'], ['info', 'surface'],
  ['warning-text', 'warning-bg'], ['info', 'info-bg'], ['success', 'success-bg'], ['danger', 'danger-bg'],
  ['border-strong', 'surface'], ['border', 'surface'], ['focus', 'surface'],
];
const SURFACES = ['bg', 'surface', 'surface-2', 'surface-inverse'];
const TYPE = [['display', 'Display: spend your days on what matters'], ['h1', 'Heading 1'], ['h2', 'Heading 2'],
  ['h3', 'Heading 3'], ['h4', 'Heading 4'], ['h5', 'Heading 5'], ['lead', 'Lead paragraph for page purpose lines.'],
  ['body', 'Body text, 16 px, line height 1.5. Values, goals and actions.'], ['small', 'Small text for secondary details.'],
  ['caption', 'Caption 13 px'], ['overline', 'Overline label']];
const BUTTONS = ['primary', 'secondary', 'ghost', 'ghost-danger', 'danger', 'success', 'link'];

function useTokens(ref, names, theme) {
  const [values, setValues] = useState({});
  useEffect(() => {
    if (!ref.current) return;
    const style = getComputedStyle(ref.current);
    setValues(Object.fromEntries(names.map((n) => [n, style.getPropertyValue(`--cs-${n}`).trim().toUpperCase()])));
  }, [ref, names, theme]);
  return values;
}

const ratio = (a, b) => (/^#[0-9A-F]{6}$/.test(a || '') && /^#[0-9A-F]{6}$/.test(b || '') ? contrastRatio(a, b).toFixed(2) : '–');

function Section({ id, title, children }) {
  return (
    <section className={styles.section} aria-labelledby={`g-${id}`} data-gallery-section={id}>
      <h2 id={`g-${id}`} className="h3">{title}</h2>
      {children}
    </section>
  );
}

function Colours({ rootRef, theme }) {
  const names = [...new Set([...SEMANTIC.flat(), ...SURFACES, ...RAMPS.flatMap((r) => STEPS.map((s) => `${r}-${s}`))])];
  const t = useTokens(rootRef, names, theme);
  return (
    <>
      <h3 className="h5">Ramps</h3>
      {RAMPS.map((ramp) => (
        <div key={ramp} className={styles.ramp}>
          <span className={styles.rampName}>{ramp}</span>
          {STEPS.map((s) => <span key={s} className={styles.rampStep} style={{ background: `var(--cs-${ramp}-${s})` }} title={`${ramp}-${s} ${t[`${ramp}-${s}`]}`}>{s}</span>)}
        </div>
      ))}
      <h3 className="h5 mt-4">Surfaces</h3>
      <div className={styles.surfaces}>
        {SURFACES.map((s) => <div key={s} className={styles.surface} style={{ background: `var(--cs-${s})` }}><code>--cs-{s}</code> {t[s]}</div>)}
      </div>
      <h3 className="h5 mt-4">Semantic pairs (contrast)</h3>
      <div className={styles.pairs}>
        {SEMANTIC.map(([fg, bg]) => (
          <div key={`${fg}-${bg}`} className={styles.pair} style={{ background: `var(--cs-${bg})`, color: `var(--cs-${fg})` }}>
            <strong>{fg}</strong> on {bg}<span className="tabular-nums">{ratio(t[fg], t[bg])}:1</span>
          </div>
        ))}
      </div>
    </>
  );
}

function Shape() {
  return (
    <>
      <h3 className="h5">Spacing</h3>
      {[1, 2, 3, 4, 5, 6, 7, 8].map((n) => (
        <div key={n} className={styles.spaceRow}><code>space-{n}</code><span className={styles.spaceBar} style={{ width: `var(--cs-space-${n})` }} /></div>
      ))}
      <h3 className="h5 mt-4">Radius and elevation</h3>
      <div className={styles.tiles}>
        {['sm', 'md', 'lg', 'xl', 'pill'].map((r) => <div key={r} className={styles.tile} style={{ borderRadius: `var(--cs-radius-${r})` }}>radius-{r}</div>)}
        {['sm', 'md', 'lg'].map((e) => <div key={e} className={styles.tile} style={{ boxShadow: `var(--cs-shadow-${e})` }}>shadow-{e}</div>)}
      </div>
    </>
  );
}

function Buttons() {
  return (
    <>
      {['', 'disabled'].map((state) => (
        <div key={state} className={styles.row}>
          {BUTTONS.map((v) => <Button key={v} variant={v} disabled={state === 'disabled'}>{v}{state ? ' (disabled)' : ''}</Button>)}
        </div>
      ))}
      <div className={styles.row}>
        <Button size="sm">Small</Button><Button>Medium</Button><Button size="lg">Large</Button>
        <Button><Icon name="plus" className="me-2" />With icon</Button>
        <Button variant="ghost" aria-label="More actions"><Icon name="more" /></Button>
        <Button disabled><Spinner animation="border" size="sm" className="me-2" aria-hidden="true" />Saving…</Button>
      </div>
    </>
  );
}

function Forms() {
  return (
    <div className={styles.formGrid}>
      <Form.Group controlId="g-text">
        <Form.Label>Text field</Form.Label>
        <Form.Control placeholder="Placeholder" aria-describedby="g-text-help" />
        <FieldHelp id="g-text-help">Help text under the field.</FieldHelp>
      </Form.Group>
      <Form.Group controlId="g-invalid">
        <Form.Label>Invalid field</Form.Label>
        <Form.Control isInvalid defaultValue="Too short" aria-describedby="g-invalid-error" />
        <FieldError id="g-invalid-error">Enter at least 3 characters.</FieldError>
      </Form.Group>
      <Form.Group controlId="g-disabled">
        <Form.Label>Disabled</Form.Label>
        <Form.Control disabled defaultValue="Can't change this" />
      </Form.Group>
      <Form.Group controlId="g-select">
        <Form.Label>Select</Form.Label>
        <Form.Select defaultValue="daily"><option value="daily">Daily</option><option value="weekly">Weekly</option></Form.Select>
      </Form.Group>
      <Form.Group controlId="g-area">
        <Form.Label>Text area</Form.Label>
        <Form.Control as="textarea" rows={2} defaultValue="Several lines of text" />
      </Form.Group>
      <Form.Group controlId="g-range">
        <Form.Label>Importance: 3</Form.Label>
        <Form.Range min={1} max={5} defaultValue={3} />
      </Form.Group>
      <fieldset>
        <legend className="form-label fs-6">Choices</legend>
        <Form.Check id="g-check" label="Checkbox" defaultChecked />
        <Form.Check id="g-radio-a" type="radio" name="g-radio" label="Radio one" defaultChecked />
        <Form.Check id="g-radio-b" type="radio" name="g-radio" label="Radio two" />
        <Form.Check id="g-switch" type="switch" label="Switch" defaultChecked />
      </fieldset>
    </div>
  );
}

function Cards() {
  return (
    <div className={styles.cards}>
      {VALUE_PALETTE.slice(0, 4).map(({ name, hex }, i) => (
        <article key={name} className={styles.card} style={valueColorVars(hex)}>
          <h3 className="h5">{name}</h3>
          <p className="small text-muted mb-2">{i + 1} goal{i ? 's' : ''} · this week {i + 1} of 4 done</p>
          <TargetBar reached={['min', 'mid', 'max', null][i]} label={`${name}: ${['Minimum', 'Target', 'Stretch', 'no'][i]} reached`} />
        </article>
      ))}
      <div className={styles.row} aria-label="Progress">
        <ProgressRing done={2} total={5} label="2 of 5 done" /><ProgressRing done={5} total={5} label="5 of 5 done" />
        <ScoreDial score={72} /><span>72/100</span>
      </div>
    </div>
  );
}

function Chips() {
  const { resolved: theme } = useTheme();
  return (
    <div className={styles.row}>
      {VALUE_PALETTE.map(({ name, hex }) => <Chip key={name} variant="value" color={accentFor(hex, theme)}>{name}</Chip>)}
      <Chip>Neutral</Chip><Chip variant="value" color="var(--cs-chart-2)">Health</Chip><Chip variant="status" tone="success">Done</Chip><Chip variant="status" tone="danger">Overdue</Chip><Chip variant="count">12</Chip>
    </div>
  );
}

function Feedback() {
  return (
    <>
      {[['info', 'Heads up: reminders appear in the app.'], ['success', 'Saved. Your report is up to date.'],
        ['warning', 'Please confirm your email address.'], ['danger', "We couldn't save the goal. Please try again."]].map(([v, text]) => (
        <Notice key={v} variant={v} role="note" onDismiss={() => {}} title={v[0].toUpperCase() + v.slice(1)}>{text}</Notice>
      ))}
      <Notice variant="neutral" banner role="note" icon="devices"
        actions={<><Button size="sm">Install</Button><Button size="sm" variant="ghost">Not now</Button></>}>
        Install CoreSync on this device for quick check-ins.
      </Notice>
      <Alert variant="danger">A react-bootstrap Alert (form errors) gets the same tint.</Alert>
      <div className={styles.row}>
        <div className={styles.toast} role="status"><Icon name="check" className="me-2" />Done: Go for a run <Button variant="link" size="sm">Undo</Button></div>
        <Spinner animation="border" role="status"><span className="visually-hidden">Loading…</span></Spinner>
      </div>
      <h3 className="h5 mt-4">Skeleton and empty state</h3>
      <div className={styles.cards}>
        <div><Skeleton kind="list" label="Loading the list" count={2} /></div>
        <EmptyState illustration="goals" action={<Button>Add a goal</Button>}>No goals yet. Add one to plan your first steps.</EmptyState>
      </div>
    </>
  );
}

function Overlays() {
  return (
    <div className={styles.cards}>
      <div className="modal-content" role="dialog" aria-label="Dialog example">
        <div className="modal-header"><h3 className="modal-title h5">Dialog title</h3><button type="button" className="btn-close" aria-label="Close" /></div>
        <div className="modal-body">Dialog body with one column of fields.</div>
        <div className="modal-footer"><Button variant="ghost">Cancel</Button><Button>Save</Button></div>
      </div>
      <ul className={`dropdown-menu show ${styles.staticMenu}`} aria-label="Menu example">
        <li><button type="button" className="dropdown-item">Open</button></li>
        <li><button type="button" className="dropdown-item active">Move up</button></li>
        <li><hr className="dropdown-divider" /></li>
        <li><button type="button" className="dropdown-item text-danger">Delete</button></li>
      </ul>
      <div>
        <Nav variant="tabs" defaultActiveKey="details" className="mb-3">
          <Nav.Item><Nav.Link eventKey="details">Details</Nav.Link></Nav.Item>
          <Nav.Item><Nav.Link eventKey="targets">Targets</Nav.Link></Nav.Item>
        </Nav>
        <Nav variant="pills" defaultActiveKey="profile">
          <Nav.Item><Nav.Link eventKey="profile">Profile</Nav.Link></Nav.Item>
          <Nav.Item><Nav.Link eventKey="account">Account</Nav.Link></Nav.Item>
        </Nav>
      </div>
    </div>
  );
}

function Icons() {
  return (
    <div className={styles.icons}>
      {Object.keys(ICONS).map((name) => <span key={name} className={styles.icon} title={name}><Icon name={name} size={20} /><code>{name}</code></span>)}
    </div>
  );
}

export default function DesignGallery() {
  const rootRef = useRef(null);
  const forced = new URLSearchParams(window.location.search).get('theme');
  const [theme, setTheme] = useState(forced === 'light' || forced === 'dark' ? forced : null);
  return (
    <div ref={rootRef} className={`${styles.gallery} ${GALLERY_MARKER}`} data-bs-theme={theme || undefined}>
      <header className={styles.top}>
        <h1>Design gallery</h1>
        <p className="text-muted">Every token and component state of the CoreSync design system (DS-09).</p>
        <div className={styles.row} role="group" aria-label="Theme">
          {[[null, 'App theme'], ['light', 'Daylight'], ['dark', 'Night']].map(([value, label]) => (
            <Button key={label} size="sm" variant={theme === value ? 'primary' : 'ghost'} aria-pressed={theme === value} onClick={() => setTheme(value)}>{label}</Button>
          ))}
        </div>
      </header>
      <Section id="colours" title="Colour"><Colours rootRef={rootRef} theme={theme} /></Section>
      <Section id="type" title="Type">
        {TYPE.map(([k, text]) => (
          <p key={k} className={styles[`type-${k}`] || (k.startsWith('h') ? k : undefined)}><code className={styles.typeKey}>{k}</code> {text}</p>
        ))}
      </Section>
      <Section id="shape" title="Space, shape, elevation"><Shape /></Section>
      <Section id="buttons" title="Buttons and links"><Buttons /><p>An <a href="#g-buttons">inline link</a> in running text.</p></Section>
      <Section id="forms" title="Form controls"><Forms /></Section>
      <Section id="cards" title="Cards and progress"><Cards /></Section>
      <Section id="chips" title="Chips and badges"><Chips /></Section>
      <Section id="feedback" title="Alerts, toasts, loading, empty states"><Feedback /></Section>
      <Section id="overlays" title="Dialogs, menus, tabs"><Overlays /></Section>
      <Section id="hints" title="Hints">
        {/* DS-21: every tip, so the visual and layout suites see all the copy */}
        <div className={styles.stack}>
          {HINTS.map((hint) => <HintCallout key={hint.id} id={hint.id} onDismiss={() => {}} onTurnOff={() => {}} />)}
        </div>
      </Section>
      <Section id="imagery" title="Illustrations, loader, divider">
        <div className={styles.row}>
          {ILLUSTRATIONS.map((name) => <figure key={name} className="m-0 text-center"><Illustration name={name} /><figcaption><code>{name}</code></figcaption></figure>)}
        </div>
        <div className={styles.row}><Loader label="Loading" /><Loader size={20} /><span className="text-muted">Reduced motion: still ring</span></div>
        <OrbitDivider />
      </Section>
      <Section id="icons" title="Icons"><Icons /></Section>
    </div>
  );
}
