export default function Note({ note }) {
  return (
    <article className="note" data-id={note.id} style={{ left: note.x, top: note.y }}>
      {note.text}
    </article>
  );
}
