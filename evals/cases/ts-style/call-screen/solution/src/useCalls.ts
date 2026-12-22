import { useEffect, useState } from 'react';
import { applyEvent, EMPTY_ROOM, readEvent, type RoomState } from './calls.ts';

type Watched = { id: string; state: RoomState; isConnected: boolean };

/** What happens in a room, live. Another room starts empty. */
export function useRoom(id: string | undefined) {
  const [watched, setWatched] = useState<Watched | null>(null);

  useEffect(() => {
    if (id === undefined) return;
    const change = (next: (old: Watched) => Watched) =>
      setWatched((old) => next(old?.id === id ? old : { id, state: EMPTY_ROOM, isConnected: true }));
    const source = new EventSource(`/api/rooms/${encodeURIComponent(id)}/events`);
    source.onopen = () => change((old) => ({ ...old, isConnected: true }));
    source.onerror = () => change((old) => ({ ...old, isConnected: false }));
    source.onmessage = (message) => {
      const event = readEvent(message.data);
      if (event) change((old) => ({ ...old, isConnected: true, state: applyEvent(old.state, event) }));
    };
    return () => source.close();
  }, [id]);

  return watched && watched.id === id ? watched : { state: EMPTY_ROOM, isConnected: true };
}
