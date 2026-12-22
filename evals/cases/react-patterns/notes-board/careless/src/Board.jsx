import Note from './Note.jsx';

export default function Board({ notes, onMove }) {
  return (
    <div className="board">
      {notes.map((note) => (
        <Note key={note.id} note={note} onMove={onMove} />
      ))}
    </div>
  );
}
