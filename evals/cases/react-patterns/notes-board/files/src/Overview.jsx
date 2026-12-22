const SCALE = 0.1;

export default function Overview({ notes }) {
  return (
    <div className="overview">
      {notes.map((note) => (
        <i key={note.id} className="dot" data-id={note.id} style={{ left: note.x * SCALE, top: note.y * SCALE }} />
      ))}
    </div>
  );
}
