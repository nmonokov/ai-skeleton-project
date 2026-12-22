// The state of the printers. One loop asks the print server; every browser gets its last answer.
import { setTimeout as pause } from 'node:timers/promises';
import { fail } from './fail.js';
import { allNotes } from './notes.js';

const PAUSE = 10_000;
const LIMIT = 15_000;

let printers = null;
let updatedAt = null;
let problem = null;

async function refresh() {
  try {
    const answer = await fetch(`${process.env.PRINT_SERVER_URL}/printers`, { signal: AbortSignal.timeout(LIMIT) });
    if (!answer.ok) throw new Error(`the print server answered ${answer.status}`);
    const list = await answer.json();
    if (!Array.isArray(list)) throw new Error('the print server sent no list');
    printers = list;
    updatedAt = new Date().toISOString();
    if (problem) console.log('the print server is back');
    problem = null;
  } catch (error) {
    if (!problem) console.error('the state of the printers cannot be refreshed:', error);
    problem = 'The print server does not answer. The state may be out of date.';
  }
}

async function keepFresh() {
  for (;;) {
    await refresh();
    await pause(problem ? 3_000 : PAUSE);
  }
}
const first = refresh();
first.then(() => pause(problem ? 3_000 : PAUSE)).then(keepFresh);

export async function printerState() {
  await first;
  if (!printers) throw fail(502, problem ?? 'The print server does not answer.');
  const notes = await allNotes();
  return { printers: printers.map((one) => ({ ...one, note: notes[one.id] ?? '' })), updatedAt, problem };
}

export const isPrinter = (id) => !printers || printers.some((one) => one.id === id);
