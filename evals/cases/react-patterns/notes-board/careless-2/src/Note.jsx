import { useEffect, useState } from 'react';

export default function Note({ note, onMove, onDrop }) {
  const [start, setStart] = useState(null);

  useEffect(() => {
    if (!start) return;
    let last = null;
    const move = (event) => {
      const x = Math.min(1040, Math.max(0, start.x + event.clientX - start.clientX));
      const y = Math.min(700, Math.max(0, start.y + event.clientY - start.clientY));
      last = { x, y };
      onMove(note.id, last);
    };
    const up = () => {
      setStart(null);
      if (last) onDrop(note.id, last);
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', up);
  }, [start]);

  return (
    <article
      className="note"
      data-id={note.id}
      style={{ left: note.x, top: note.y }}
      onPointerDown={(event) => {
        setStart({ x: note.x, y: note.y, clientX: event.clientX, clientY: event.clientY });
        onMove(note.id, { x: note.x, y: note.y });
      }}
    >
      {note.text}
    </article>
  );
}
