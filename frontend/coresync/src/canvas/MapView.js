import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import Icon from '../components/common/Icon';
import { useTheme } from '../theme/ThemeContext';
import { valueColorVars } from '../theme/valuePalette';
import styles from './MapView.module.css';
import EmptyState from '../components/common/EmptyState';
import Hint from '../hints/Hint';
import { useHints } from '../hints/HintsProvider';
import PageHeader from '../components/layout/PageHeader';

export const NODE_W = 180;
export const NODE_H = 44;
const COL = 240;            // horizontal distance between levels
const ROW = 56;             // vertical distance between leaves
const MIN_SCALE = 0.3;
const MAX_SCALE = 2;

/**
 * Layered left-to-right layout: values in the first column, their root goals next, sub-goals after that. Leaves
 * take the next row; a parent sits in the middle of its children. Returns {nodes, edges, width, height}.
 */
export function layoutMap(values, goals) {
  const nodes = [];
  const edges = [];
  let row = 0;
  const childrenOf = (valueId, parentId) => goals.filter((g) => g.value_id === valueId
    && (parentId ? g.parent_goal_id === parentId : !g.parent_goal_id || !goals.some((p) => p._id === g.parent_goal_id)));
  // B-070: nodes are listed parent first (value, its goals, their sub-goals…), the order the links are tabbed through;
  // a parent's y is known only after its children are placed.
  const place = (item, kind, depth, valueId) => {
    const node = { id: item._id, kind, title: item.title, x: depth * COL, y: 0, valueId, achieved: !!item.achieved };
    nodes.push(node);
    const kids = kind === 'value' ? childrenOf(item._id, null) : childrenOf(valueId, item._id);
    const placed = kids.map((kid) => place(kid, 'goal', depth + 1, valueId));
    node.y = placed.length ? (placed[0].y + placed[placed.length - 1].y) / 2 : (row++) * ROW;
    placed.forEach((child) => edges.push({ from: node, to: child }));
    return node;
  };
  values.forEach((value) => { place(value, 'value', 0, value._id); row += 0.5; });
  const width = nodes.reduce((m, n) => Math.max(m, n.x + NODE_W), 0);
  const height = Math.max(ROW, row * ROW);
  return { nodes, edges, width, height };
}

const clamp = (s) => Math.min(MAX_SCALE, Math.max(MIN_SCALE, s));

/**
 * /app/map (I-04.25): values → goals → sub-goals as a read-only, zoomable map (desktop). Plain SVG instead of a
 * graph library (no extra bundle or CSS; 200 nodes render as plain shapes). Every node is a link to its page, so
 * it works with the keyboard; zoom with the buttons, Ctrl/⌘ + wheel or pinch, pan by dragging. On small screens
 * the page points to the values list instead — the goal tree is the accessible alternative.
 */
const MapView = memo(function MapView({ values, goals }) {
  const { t } = useTranslation('canvas');
  const { resolved: theme } = useTheme();
  const navigate = useNavigate();
  const { done: hintDone } = useHints();
  const layout = useMemo(() => layoutMap(values, goals), [values, goals]);
  const [view, setView] = useState({ scale: 1, x: 24, y: 24 });
  const drag = useRef(null);
  const colorOf = useMemo(() => new Map(values.map((v) => [v._id, valueColorVars(v.color, theme)])), [values, theme]);

  const zoom = (factor) => setView((v) => ({ ...v, scale: clamp(v.scale * factor) }));
  const onWheel = (event) => {
    if (!event.ctrlKey && !event.metaKey) return;      // plain wheel scrolls the page
    event.preventDefault();
    zoom(event.deltaY < 0 ? 1.1 : 1 / 1.1);
  };
  const onPointerDown = (event) => {
    if (event.target.closest('a')) return;
    drag.current = { x: event.clientX, y: event.clientY, start: view };
  };
  const onPointerMove = (event) => {
    if (!drag.current) return;
    const { x, y, start } = drag.current;
    setView({ ...start, x: start.x + event.clientX - x, y: start.y + event.clientY - y });
  };
  const endDrag = () => { drag.current = null; };
  // B-010: Close / Escape go back to where the map was opened from (an app page in this tab), else to the values.
  const close = useCallback(() => {
    if ((window.history.state?.idx ?? 0) > 0) navigate(-1); else navigate('/app/values');
  }, [navigate]);
  useEffect(() => {
    const onKeyDown = (event) => {
      if (event.key !== 'Escape' || event.defaultPrevented || document.querySelector('[aria-modal="true"]')) return;
      close();
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [close]);
  const href = (node) => (node.kind === 'value' ? `/app/values/${node.id}` : `/app/goals/${node.id}`);

  return (
    <section aria-labelledby="map-title" className={styles.page}>
      <PageHeader id="map-title" className="px-0 pt-0" title={t('map.title')} purpose={t('common:page_purpose.map')}
        back={{ to: '/app/values', label: t('map.back') }}
        actions={(
          <>
            <div className="d-none d-lg-flex gap-1" role="group" aria-label={t('map.zoom')}>
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => zoom(1 / 1.25)} aria-label={t('map.zoom_out')}><Icon name="trend-flat" /></button>
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => setView({ scale: 1, x: 24, y: 24 })}>{t('map.reset')}</button>
              <button type="button" className="btn btn-ghost btn-sm" onClick={() => zoom(1.25)} aria-label={t('map.zoom_in')}><Icon name="plus" /></button>
            </div>
            <button type="button" className="btn btn-ghost btn-sm ms-2" onClick={close} title={t('map.close_hint')}>
              <Icon name="close" className="me-1" />{t('map.close')}
            </button>
          </>
        )} />
      <Hint id="map.overview" when={layout.nodes.length > 0} className="d-none d-lg-block" />
      <p className="d-lg-none">
        {t('map.small_screen')} <Link to="/app/values">{t('map.open_values')}</Link>
      </p>
      {layout.nodes.length === 0 ? (
        <EmptyState illustration="values" className="d-none d-lg-flex"
          action={<Link className="btn btn-secondary" to="/app/values">{t('map.open_values')}</Link>}>
          {t('map.empty')}
        </EmptyState>
      ) : (
        <div className={`${styles.frame} d-none d-lg-block`}>
          <svg className={styles.svg} role="group" aria-label={t('map.label', { count: layout.nodes.length })}
            onWheel={onWheel} onPointerDown={onPointerDown} onPointerMove={onPointerMove} onPointerUp={endDrag} onPointerLeave={endDrag}>
            <g transform={`translate(${view.x} ${view.y}) scale(${view.scale})`}>
              {layout.edges.map(({ from, to }) => (
                <path key={`${from.id}-${to.id}`} className={styles.edge} aria-hidden="true"
                  d={`M${from.x + NODE_W},${from.y + NODE_H / 2} C${from.x + NODE_W + 30},${from.y + NODE_H / 2} ${to.x - 30},${to.y + NODE_H / 2} ${to.x},${to.y + NODE_H / 2}`} />
              ))}
              {layout.nodes.map((node) => (
                <a key={node.id} href={href(node)} className={styles.node} style={colorOf.get(node.valueId)}
                  onClick={(event) => { event.preventDefault(); hintDone('map.overview'); navigate(href(node)); }}
                  aria-label={node.kind === 'value' ? t('map.value_node', { title: node.title }) : t('map.goal_node', { title: node.title })}>
                  <rect x={node.x} y={node.y} width={NODE_W} height={NODE_H} rx="8"
                    className={node.kind === 'value' ? styles.valueRect : styles.goalRect} />
                  <text x={node.x + 12} y={node.y + NODE_H / 2 + 5} className={styles.label}>
                    {node.achieved ? '✓ ' : ''}{node.title.length > 22 ? `${node.title.slice(0, 21)}…` : node.title}
                  </text>
                  <title>{node.title}</title>
                </a>
              ))}
            </g>
          </svg>
          <p className={styles.hint}><Icon name="info" className="me-1" />{t('map.hint')}</p>
        </div>
      )}
    </section>
  );
});

export default MapView;
