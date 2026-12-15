import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';

const EDGE = 56;        // px from the scroller's visible edge where dragging starts to scroll it
const MAX_SPEED = 18;   // px per frame at the very edge
const SLOP = 4;         // px the pointer must travel before a press on the handle becomes a drag

/** The element that scrolls `el` vertically: the nearest overflow-y auto/scroll ancestor, else the document. */
function scrollerOf(el) {
  for (let node = el?.parentElement; node; node = node.parentElement) {
    const { overflowY } = getComputedStyle(node);
    if ((overflowY === 'auto' || overflowY === 'scroll') && node.scrollHeight > node.clientHeight) return node;
  }
  return document.scrollingElement || document.documentElement;
}

/** Viewport position of `el`'s layout box, ignoring its transform. */
function slotOf(el) {
  const parent = el.offsetParent;
  if (!parent) {
    const rect = el.getBoundingClientRect();
    return { left: rect.left, top: rect.top };
  }
  const box = parent.getBoundingClientRect();
  return { left: box.left + parent.clientLeft + el.offsetLeft, top: box.top + parent.clientTop + el.offsetTop };
}

const scrollTopOf = (scroller) => (scroller ? scroller.scrollTop : 0);

function visibleBox(scroller) {
  if (scroller === document.scrollingElement || scroller === document.documentElement) {
    return { top: 0, bottom: window.innerHeight };
  }
  const rect = scroller.getBoundingClientRect();
  return { top: Math.max(0, rect.top), bottom: Math.min(window.innerHeight, rect.bottom) };
}

/**
 * B-115: drag-to-reorder for a grid of cards by a handle, with mouse, touch and pen alike (Pointer Events), and the
 * arrow keys on the handle. While dragging, the list shows the new order live (`order`), the dragged card follows
 * the pointer (`dragStyle`) and the page scrolls near its edges. On release `onMove(from, to)` commits once.
 *
 *   const sortable = useSortableGrid(ids, onMove);
 *   sortable.order          ids in display order (the preview while dragging)
 *   sortable.itemRef(id)    ref callback for each card
 *   sortable.handleProps(id, index)   spread on the handle <button>
 *   sortable.dragging       id being dragged, or null
 *   sortable.dragStyle(id)  inline style for the dragged card
 */
export function useSortableGrid(ids, onMove) {
  const [drag, setDrag] = useState(null);       // {id, from, to, x, y, grabX, grabY}
  const items = useRef(new Map());
  const handles = useRef(new Map());
  const state = useRef({ drag: null, pending: null, scroller: null, frame: 0, pointer: null, slots: null });
  const [offset, setOffset] = useState(null);   // translate of the dragged card from its slot
  const focusAfterMove = useRef(null);

  const order = drag ? (() => {
    const next = ids.filter((id) => id !== drag.id);
    next.splice(drag.to, 0, drag.id);
    return next;
  })() : ids;

  // Which slot is the pointer over? The slots are measured once, when the drag starts (in the scroller's content
  // coordinates, so auto-scroll doesn't move them): hit-testing the live cards instead would flip the target back
  // and forth as the preview moves them under a still pointer. Between slots the target stays where it was.
  const update = useCallback((x, y) => {
    const current = state.current.drag;
    if (!current) return;
    const dy = scrollTopOf(state.current.scroller);
    let to = current.to;
    (state.current.slots || []).forEach((slot, index) => {
      if (x >= slot.left && x <= slot.right && y + dy >= slot.top && y + dy <= slot.bottom) to = index;
    });
    const next = { ...current, to, x, y };
    state.current.drag = next;
    setDrag(next);
  }, []);

  const autoScroll = useCallback(() => {
    const { drag: current, scroller, pointer } = state.current;
    if (!current || !scroller || !pointer) return;
    const box = visibleBox(scroller);
    let speed = 0;
    if (pointer.y < box.top + EDGE) speed = -MAX_SPEED * Math.min(1, (box.top + EDGE - pointer.y) / EDGE);
    else if (pointer.y > box.bottom - EDGE) speed = MAX_SPEED * Math.min(1, (pointer.y - (box.bottom - EDGE)) / EDGE);
    if (speed) {
      scroller.scrollTop += speed;
      update(pointer.x, pointer.y);
    }
    state.current.frame = requestAnimationFrame(autoScroll);
  }, [update]);

  const finish = useCallback((commit) => {
    const current = state.current.drag;
    cancelAnimationFrame(state.current.frame);
    state.current.drag = null;
    state.current.pending = null;
    state.current.pointer = null;
    state.current.slots = null;
    document.body.style.userSelect = '';
    setDrag(null);
    setOffset(null);
    if (commit && current && current.to !== current.from) {
      focusAfterMove.current = current.id;
      onMove(current.from, current.to);
    }
  }, [onMove]);

  useEffect(() => () => cancelAnimationFrame(state.current.frame), []);

  // The dragged card sits in its preview slot; shift it so the grabbed point stays under the pointer. The slot comes
  // from layout offsets (transforms don't change them), so applying the shift can't feed back into the measure.
  useLayoutEffect(() => {
    if (!drag) return;
    const el = items.current.get(drag.id);
    if (!el) return;
    const slot = slotOf(el);
    const x = Math.round(drag.x - drag.grabX - slot.left);
    const y = Math.round(drag.y - drag.grabY - slot.top);
    setOffset((now) => (now && now.x === x && now.y === y ? now : { x, y }));
  }, [drag]);

  // After a keyboard or drag move, keep the focus on the moved card's handle (React moved its node).
  useEffect(() => {
    const id = focusAfterMove.current;
    if (id && handles.current.get(id) && document.activeElement !== handles.current.get(id)) handles.current.get(id).focus();
    focusAfterMove.current = null;
  }, [ids]);

  const handleProps = (id, index) => ({
    ref: (node) => { if (node) handles.current.set(id, node); else handles.current.delete(id); },
    onPointerDown: (event) => {
      if (event.button !== 0 || ids.length < 2) return;
      event.currentTarget.setPointerCapture?.(event.pointerId);
      const rect = items.current.get(id).getBoundingClientRect();
      state.current.pending = { id, from: index, x0: event.clientX, y0: event.clientY,
        grabX: event.clientX - rect.left, grabY: event.clientY - rect.top };
    },
    onPointerMove: (event) => {
      const { pending, drag: current } = state.current;
      if (!current && pending) {
        if (Math.hypot(event.clientX - pending.x0, event.clientY - pending.y0) < SLOP) return;
        const started = { id: pending.id, from: pending.from, to: pending.from, x: event.clientX, y: event.clientY,
          grabX: pending.grabX, grabY: pending.grabY };
        state.current.drag = started;
        state.current.scroller = scrollerOf(items.current.get(pending.id));
        const dy = scrollTopOf(state.current.scroller);
        state.current.slots = ids.map((itemId) => {
          const rect = items.current.get(itemId)?.getBoundingClientRect() || { left: 0, right: 0, top: 0, bottom: 0 };
          return { left: rect.left, right: rect.right, top: rect.top + dy, bottom: rect.bottom + dy };
        });
        document.body.style.userSelect = 'none';
        setDrag(started);
        state.current.frame = requestAnimationFrame(autoScroll);
      }
      if (!state.current.drag) return;
      event.preventDefault();
      state.current.pointer = { x: event.clientX, y: event.clientY };
      update(event.clientX, event.clientY);
    },
    onPointerUp: () => finish(true),
    onPointerCancel: () => finish(false),
    onLostPointerCapture: () => { if (state.current.drag) finish(true); },
    onKeyDown: (event) => {
      const step = { ArrowUp: -1, ArrowLeft: -1, ArrowDown: 1, ArrowRight: 1 }[event.key];
      if (event.key === 'Escape' && state.current.drag) { event.preventDefault(); finish(false); return; }
      if (!step) return;
      event.preventDefault();
      const to = index + step;
      if (to < 0 || to >= ids.length) return;
      focusAfterMove.current = id;
      onMove(index, to);
    },
  });

  return {
    order,
    dragging: drag?.id ?? null,
    itemRef: (id) => (node) => { if (node) items.current.set(id, node); else items.current.delete(id); },
    handleProps,
    dragStyle: (id) => (drag?.id === id && offset ? { transform: `translate(${offset.x}px, ${offset.y}px)` } : undefined),
  };
}
