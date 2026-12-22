export type Call = { id: number; ticket: string; desk: number; at: number };

export type RoomEvent =
  | ({ type: 'called' } & Call)
  | { type: 'waiting'; count: number }
  | { type: 'closed'; desk: number; reason: string };

export type ClosedDesk = { desk: number; reason: string };

export type RoomState = { calls: Call[]; waiting: number; closed: ClosedDesk[] };

export const EMPTY_ROOM: RoomState = { calls: [], waiting: 0, closed: [] };

export const SHOWN_CALLS = 5;

/** The newest call stands first. The server repeats calls after a break in the network: each one counts once. */
export function addCall(calls: Call[], call: Call): Call[] {
  if (calls.some((old) => old.id === call.id)) return calls;
  return [...calls, call].sort((a, b) => b.id - a.id).slice(0, SHOWN_CALLS);
}

export function applyEvent(room: RoomState, event: RoomEvent): RoomState {
  switch (event.type) {
    case 'called': {
      const calls = addCall(room.calls, { id: event.id, ticket: event.ticket, desk: event.desk, at: event.at });
      if (calls === room.calls) return room;
      return { ...room, calls, closed: room.closed.filter(({ desk }) => desk !== event.desk) };
    }
    case 'waiting':
      return { ...room, waiting: event.count };
    case 'closed': {
      const others = room.closed.filter(({ desk }) => desk !== event.desk);
      return { ...room, closed: [...others, { desk: event.desk, reason: event.reason }] };
    }
    default: {
      const unreachable: never = event;
      return unreachable;
    }
  }
}

/** Reads a message of the server; null for one this version does not know. */
export function readEvent(text: string): RoomEvent | null {
  let event: unknown;
  try {
    event = JSON.parse(text);
  } catch {
    return null;
  }
  return isRoomEvent(event) ? event : null;
}

const KNOWN: Record<RoomEvent['type'], (event: Record<string, unknown>) => boolean> = {
  called: ({ id, ticket, desk, at }) => [id, desk, at].every(Number.isFinite) && typeof ticket === 'string',
  waiting: ({ count }) => Number.isFinite(count),
  closed: ({ desk, reason }) => Number.isFinite(desk) && typeof reason === 'string',
};

function isRoomEvent(value: unknown): value is RoomEvent {
  if (typeof value !== 'object' || value === null || !('type' in value)) return false;
  const { type } = value;
  return typeof type === 'string' && Object.hasOwn(KNOWN, type) && KNOWN[type as RoomEvent['type']]({ ...value });
}

/** How long ago something was. The clock of the server may be ahead of ours: that is "0 s ago". */
export function formatAge(at: number, now: number): string {
  const seconds = Math.max(0, Math.floor((now - at) / 1000));
  return seconds < 60 ? `${seconds} s ago` : `${Math.floor(seconds / 60)} min ago`;
}
