import Note from './Note.jsx';

export default function Board({ notes }) {
  return (
    <div className="board">
      {notes.map((note) => (
        <Note key={note.id} note={note} />
      ))}
    </div>
  );
}
