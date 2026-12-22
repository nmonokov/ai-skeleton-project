import { useEffect, useState } from 'react';
import { getNotes, moveNote } from './api.js';
import Board from './Board.jsx';
import Overview from './Overview.jsx';

const EVERY = 2000;

export default function App() {
  const [notes, setNotes] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = () =>
      getNotes().then(
        (answer) => {
          setNotes(answer);
          setError('');
        },
        (reason) => setError(reason.message)
      );
    load();
    const timer = setInterval(load, EVERY);
    return () => clearInterval(timer);
  }, []);

  return (
    <>
      {error && <p role="alert" className="error">The board is not up to date: {error}</p>}
      {notes ? (
        <>
          <Board notes={notes} onMove={(id, place) => { setNotes((all) => all.map((note) => (note.id === id ? { ...note, ...place } : note))); moveNote(id, place); }} />
          <Overview notes={notes} />
        </>
      ) : (
        <p>Loading...</p>
      )}
    </>
  );
}
