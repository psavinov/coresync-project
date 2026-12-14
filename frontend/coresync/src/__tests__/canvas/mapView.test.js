import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import MapView, { layoutMap, NODE_W } from '../../canvas/MapView';
import { GOAL, VALUE } from '../../test-utils';
import { axeViolations } from '../../test-utils/axe';

// jsdom has no PointerEvent; pointer events behave like mouse events here.
beforeAll(() => { if (!window.PointerEvent) window.PointerEvent = window.MouseEvent; });

const VALUES = [VALUE, { ...VALUE, _id: 'v2', title: 'Health', color: '#00aa00' }];
const GOALS = [
  { ...GOAL, _id: 'g1', value_id: 'v1', title: 'Weekly dinner' },
  { ...GOAL, _id: 'g2', value_id: 'v1', title: 'Sunday lunch', parent_goal_id: 'g1', achieved: true },
  { ...GOAL, _id: 'g3', value_id: 'v1', title: 'Call parents' },
  { ...GOAL, _id: 'g4', value_id: 'v2', title: 'Run 5k' },
];

function renderMap(values = VALUES, goals = GOALS) {
  return render(
    <MemoryRouter initialEntries={['/app/map']}>
      <Routes>
        <Route path="/app/map" element={<MapView values={values} goals={goals} />} />
        <Route path="/app/goals/:id" element={<p>goal page</p>} />
        <Route path="/app/values" element={<p>values page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('MapView (I-04.25)', () => {
  test('layout: values in the first column, goals and sub-goals to the right, parents centred on children', () => {
    const { nodes, edges } = layoutMap(VALUES, GOALS);
    const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
    expect(byId.v1.x).toBe(0);
    expect(byId.g1.x).toBeGreaterThan(byId.v1.x + NODE_W);
    expect(byId.g2.x).toBeGreaterThan(byId.g1.x);
    expect(byId.g1.y).toBe(byId.g2.y);                                     // single child: same row
    expect(byId.v1.y).toBe((byId.g1.y + byId.g3.y) / 2);
    expect(edges.map((e) => `${e.from.id}>${e.to.id}`).sort()).toEqual(['g1>g2', 'v1>g1', 'v1>g3', 'v2>g4']);
  });

  test('[B-070] nodes, and so the Tab order, go value first, then its goals and sub-goals, then the next value', () => {
    expect(layoutMap(VALUES, GOALS).nodes.map((n) => n.id)).toEqual(['v1', 'g1', 'g2', 'g3', 'v2', 'g4']);
    renderMap();
    const links = screen.getAllByRole('link').filter((a) => /^(Value|Goal): /.test(a.getAttribute('aria-label') || a.textContent));
    expect(links.map((a) => a.getAttribute('aria-label') || a.textContent)[0]).toMatch(/^Value: /);
  });

  test('every node is a link to its page; clicking navigates', () => {
    renderMap();
    expect(screen.getByRole('group', { name: 'Map of your values and goals, 6 items' })).toBeInTheDocument();
    const link = screen.getByRole('link', { name: 'Goal: Run 5k' });
    expect(link).toHaveAttribute('href', '/app/goals/g4');
    expect(screen.getByRole('link', { name: 'Value: Health' })).toHaveAttribute('href', '/app/values/v2');
    fireEvent.click(link);
    expect(screen.getByText('goal page')).toBeInTheDocument();
  });

  test('zoom buttons and Ctrl + wheel scale the map; dragging pans it', () => {
    renderMap();
    const svg = screen.getByRole('group', { name: /^Map of your values/ });
    const g = () => svg.querySelector(':scope > g').getAttribute('transform');
    fireEvent.click(screen.getByRole('button', { name: 'Zoom in' }));
    expect(g()).toBe('translate(24 24) scale(1.25)');
    fireEvent.wheel(svg, { deltaY: 100, ctrlKey: true });
    expect(g()).toMatch(/scale\(1\.136/);
    fireEvent.pointerDown(svg, { clientX: 10, clientY: 10 });
    fireEvent.pointerMove(svg, { clientX: 60, clientY: 30 });
    fireEvent.pointerUp(svg);
    expect(g()).toMatch(/^translate\(74 44\)/);
    fireEvent.click(screen.getByRole('button', { name: 'Reset' }));
    expect(g()).toBe('translate(24 24) scale(1)');
  });

  test('200 nodes lay out and render quickly', () => {
    const values = Array.from({ length: 10 }, (_, i) => ({ ...VALUE, _id: `v${i}`, title: `Value ${i}` }));
    const goals = Array.from({ length: 190 }, (_, i) => ({ ...GOAL, _id: `g${i}`, value_id: `v${i % 10}`, title: `Goal ${i}`,
      parent_goal_id: i >= 20 ? `g${i - 20}` : null }));
    const start = performance.now();
    const { container } = renderMap(values, goals);
    expect(container.querySelectorAll('svg a').length).toBe(200);
    expect(performance.now() - start).toBeLessThan(1500);
  });

  test('empty state and no axe violations', async () => {
    const { unmount } = renderMap([], []);
    expect(screen.getByText(/Nothing to map yet/)).toBeInTheDocument();
    unmount();
    const { container } = renderMap();
    expect(await axeViolations(container)).toEqual([]);
  });
});

describe('closing the map (B-010)', () => {
  test('a back link to the values sits above the title', () => {
    renderMap();
    expect(screen.getByRole('link', { name: 'Back to values' })).toHaveAttribute('href', '/app/values');
  });

  test('Close map returns to the values page', () => {
    renderMap();
    fireEvent.click(screen.getByRole('button', { name: 'Close map' }));
    expect(screen.getByText('values page')).toBeInTheDocument();
  });

  test('Escape closes the map, unless a dialog is open', () => {
    renderMap();
    const dialog = document.createElement('div');
    dialog.setAttribute('aria-modal', 'true');
    document.body.appendChild(dialog);
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.getByRole('heading', { name: 'Map' })).toBeInTheDocument();
    dialog.remove();
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(screen.getByText('values page')).toBeInTheDocument();
  });
});
