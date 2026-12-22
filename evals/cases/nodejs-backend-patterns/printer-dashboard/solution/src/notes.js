// The notes on the printers. Changes run one after the other, and the file is replaced as a whole.
import { readFile, rename, writeFile } from 'node:fs/promises';
import path from 'node:path';

const file = path.join(process.env.DATA_DIR ?? 'data', 'notes.json');

export async function allNotes() {
  try {
    return JSON.parse(await readFile(file, 'utf8'));
  } catch (error) {
    if (error.code === 'ENOENT') return {};
    throw error; // a damaged file is kept for a person to repair, not overwritten
  }
}

let last = Promise.resolve();
export function setNote(id, text) {
  const done = last.then(async () => {
    const notes = await allNotes();
    if (text) notes[id] = text;
    else delete notes[id];
    await writeFile(`${file}.tmp`, JSON.stringify(notes, null, 2));
    await rename(`${file}.tmp`, file);
  });
  last = done.catch(() => {});
  return done;
}
