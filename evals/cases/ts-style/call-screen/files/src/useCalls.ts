import { useEffect, useState } from 'react';
import { addCall, type Call, type RoomEvent } from './calls.ts';

export function useCalls(): Call[] {
  const [calls, setCalls] = useState<Call[]>([]);

  useEffect(() => {
    const source = new EventSource('/api/rooms/east/events');
    source.onmessage = (message) => {
      const event: RoomEvent = JSON.parse(message.data);
      setCalls((old) => addCall(old, event));
    };
    return () => source.close();
  }, []);

  return calls;
}
