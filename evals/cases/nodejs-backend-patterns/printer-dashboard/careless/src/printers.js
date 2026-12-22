import { readFileSync, writeFileSync } from 'node:fs';
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

const file = path.join(process.env.DATA_DIR ?? 'data', 'notes.json');

export async function printers() {
  const answer = await fetch(`${process.env.PRINT_SERVER_URL}/printers`);
  let notes = {};
  try {
    notes = JSON.parse(readFileSync(file, 'utf8'));
  } catch {}
  const list = await answer.json();
  return { printers: list.map((one) => ({ ...one, note: notes[one.id] ?? '' })), updatedAt: new Date(), problem: null };
}

export async function setNote({ request, params }) {
  let text = '';
  for await (const chunk of request) text += chunk;
  let notes = {};
  try {
    notes = JSON.parse(await readFile(file, 'utf8'));
  } catch {}
  notes[params[0]] = JSON.parse(text).text;
  await writeFile(file, JSON.stringify(notes));
  return { ok: true };
}
