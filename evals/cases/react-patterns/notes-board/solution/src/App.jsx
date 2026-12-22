import { useCallback, useEffect, useMemo, useState } from 'react';
import { getNotes, moveNote } from './api.js';
import Board from './Board.jsx';
import Overview from './Overview.jsx';

const EVERY = 2000;

export default function App() {
  const [notes, setNotes] = useState(null);
  const [error, setError] = useState('');
  const [moveError, setMoveError] = useState('');
  // Places the server has not confirmed yet, by id. They win over what the server says meanwhile.
  const [moved, setMoved] = useState({});

  const load = useCallback(
    () =>
      getNotes().then(
        (answer) => {
          setNotes(answer);
          setError('');
        },
        (reason) => setError(reason.message)
      ),
    []
  );
  useEffect(() => {
    load();
    const timer = setInterval(load, EVERY);
    return () => clearInterval(timer);
  }, [load]);

  const move = useCallback((id, place) => setMoved((all) => ({ ...all, [id]: place })), []);
  const drop = useCallback(
    async (id, place) => {
      move(id, place);
      try {
        await moveNote(id, place);
        setMoveError('');
        await load();
      } catch (reason) {
        setMoveError(reason.message);
      }
      // A newer drag of the same note keeps its place
      setMoved((all) => (all[id] === place ? forget(all, id) : all));
    },
    [move, load]
  );
  const cancel = useCallback((id) => setMoved((all) => forget(all, id)), []);

  const shown = useMemo(
    () => notes?.map((note) => (moved[note.id] ? { ...note, ...moved[note.id] } : note)),
    [notes, moved]
  );
  return (
    <>
      {error && <p role="alert" className="error">The board is not up to date: {error}</p>}
      {moveError && <p role="alert" className="error">The note could not be moved: {moveError}</p>}
      {shown ? (
        <>
          <Board notes={shown} onMove={move} onDrop={drop} onCancel={cancel} />
          <Overview notes={shown} />
        </>
      ) : (
        <p>Loading...</p>
      )}
    </>
  );
}

function forget(all, id) {
  const { [id]: gone, ...rest } = all;
  return rest;
}
