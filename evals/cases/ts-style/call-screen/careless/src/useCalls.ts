import { useEffect, useState } from 'react';
import { addCall, type Call } from './calls.ts';

export function useCalls(room: string) {
  const [calls, setCalls] = useState<Call[]>([]);
  const [waiting, setWaiting] = useState(0);
  const [closed, setClosed] = useState<any[]>([]);
  const [fresh, setFresh] = useState(0);

  useEffect(() => {
    if (!room) return;
    const source = new EventSource(`/api/rooms/${room}/events`);
    source.onmessage = (message) => {
      const event = JSON.parse(message.data);
      if (event.type === 'waiting') setWaiting(event.count);
      else if (event.type === 'closed') setClosed((old) => [...old, event]);
      else {
        setCalls((old) => addCall(old, event));
        setClosed((old) => old.filter((one) => one.desk !== event.desk));
        setFresh(event.id);
        setTimeout(() => setFresh(0), 3000);
      }
    };
  }, [room]);

  return { calls, waiting, closed, fresh };
}
