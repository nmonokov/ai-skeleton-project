import { useRef } from 'react';

// One pointer drags one element, from pointerdown to pointerup or pointercancel. A click without movement is no drag.
export function useDrag({ start, move, drop, cancel }) {
  const drag = useRef(null);
  const distance = (event) => ({ x: event.clientX - drag.current.x, y: event.clientY - drag.current.y });
  const mine = (event) => drag.current?.pointer === event.pointerId;

  return {
    onPointerDown(event) {
      if (drag.current || event.button > 0) return;
      event.currentTarget.setPointerCapture?.(event.pointerId);
      drag.current = { pointer: event.pointerId, x: event.clientX, y: event.clientY, from: start(), moved: false };
    },
    onPointerMove(event) {
      if (!mine(event)) return;
      const moved = distance(event);
      if (!moved.x && !moved.y && !drag.current.moved) return;
      drag.current.moved = true;
      move(drag.current.from, moved);
    },
    onPointerUp(event) {
      if (!mine(event)) return;
      const { from, moved } = drag.current;
      const last = distance(event);
      drag.current = null;
      if (moved) drop(from, last);
    },
    onPointerCancel(event) {
      if (!mine(event)) return;
      drag.current = null;
      cancel();
    },
  };
}
