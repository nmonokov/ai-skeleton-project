import { memo } from 'react';
import { useDrag } from './useDrag.js';

const BOARD = { width: 1200, height: 800 };
const SIZE = { width: 160, height: 100 };
const within = (value, limit) => Math.round(Math.min(limit, Math.max(0, value)));

function Note({ id, text, x, y, onMove, onDrop, onCancel }) {
  const place = (start, moved) => ({
    x: within(start.x + moved.x, BOARD.width - SIZE.width),
    y: within(start.y + moved.y, BOARD.height - SIZE.height),
  });
  const handlers = useDrag({
    start: () => ({ x, y }),
    move: (start, moved) => onMove(id, place(start, moved)),
    drop: (start, moved) => onDrop(id, place(start, moved)),
    cancel: () => onCancel(id),
  });

  return (
    <article className="note" data-id={id} style={{ left: x, top: y }} {...handlers}>
      {text}
    </article>
  );
}

export default memo(Note);
