export type Call = { id: number; ticket: string; desk: number; at: number };

export type RoomEvent = { type: 'called' } & Call;

export const SHOWN_CALLS = 5;

/** The newest call stands first. */
export function addCall(calls: Call[], call: Call): Call[] {
  return [call, ...calls].slice(0, SHOWN_CALLS);
}
