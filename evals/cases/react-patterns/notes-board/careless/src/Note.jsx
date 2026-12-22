import { useEffect, useState } from 'react';

export default function Note({ note, onMove }) {
  const [start, setStart] = useState(null);

  useEffect(() => {
    if (!start) return;
    const move = (event) => {
      const x = Math.min(1040, Math.max(0, start.x + event.clientX - start.clientX));
      const y = Math.min(700, Math.max(0, start.y + event.clientY - start.clientY));
      onMove(note.id, { x, y });
    };
    const up = () => setStart(null);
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
