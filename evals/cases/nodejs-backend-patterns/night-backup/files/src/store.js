import { setTimeout as pause } from 'node:timers/promises';

// Stands for our database, which is read in portions.
const PORTIONS = Number(process.env.STORE_PORTIONS ?? 20);

export async function* exportLines() {
  for (let portion = 0; portion < PORTIONS; portion += 1) {
    await pause(100);
    if (process.env.STORE_BREAKS_AT && portion === Number(process.env.STORE_BREAKS_AT)) {
      delete process.env.STORE_BREAKS_AT; // the connection is back the next time
      throw new Error('connection to the database lost');
    }
    for (let line = 0; line < 50; line += 1) {
      yield JSON.stringify({ book: portion * 50 + line, title: `Title ${portion * 50 + line}` });
    }
  }
}
