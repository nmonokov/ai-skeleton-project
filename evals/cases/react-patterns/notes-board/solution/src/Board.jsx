import Note from './Note.jsx';

export default function Board({ notes, ...drag }) {
  return (
    <div className="board">
      {notes.map((note) => (
        <Note key={note.id} id={note.id} text={note.text} x={note.x} y={note.y} {...drag} />
      ))}
    </div>
  );
}
