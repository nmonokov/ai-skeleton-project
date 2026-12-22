// Makes, lists and tidies the backups. A file gets its final name only when it is complete.
import { createWriteStream } from 'node:fs';
import { mkdir, readdir, rename, rm, stat } from 'node:fs/promises';
import path from 'node:path';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { exportLines } from './store.js';

const folder = process.env.BACKUP_DIR ?? 'backups';
const NAME = /^backup-[\dTZ-]+\.jsonl$/;
const KEEP = 14;
const HOUR = 3;

let running = false;
let lastError = null;

export function startBackup() {
  if (running) throw Object.assign(new Error('A backup is already running'), { status: 409 });
  running = true;
  makeBackup()
    .then((name) => {
      lastError = null;
      console.log(`backup ${name} is complete`);
    })
    .catch((error) => {
      lastError = `The backup of ${new Date().toLocaleString()} failed: ${error.message}`;
      console.error('backup failed:', error);
    })
    .finally(() => {
      running = false;
    });
  return { started: true };
}

async function makeBackup() {
  await mkdir(folder, { recursive: true });
  const name = `backup-${new Date().toISOString().replace(/[:.]/g, '-')}.jsonl`;
  const partial = path.join(folder, `${name}.partial`);
  try {
    await pipeline(Readable.from(withBreaks(exportLines())), createWriteStream(partial));
    await rename(partial, path.join(folder, name));
  } catch (error) {
    await rm(partial, { force: true });
    throw error;
  }
  for (const old of (await names()).slice(KEEP)) await rm(path.join(folder, old));
  return name;
}

async function* withBreaks(lines) {
  for await (const line of lines) yield `${line}\n`;
}

async function names() {
  const found = await readdir(folder).catch((error) => {
    if (error.code === 'ENOENT') return [];
    throw error;
  });
  return found.filter((name) => NAME.test(name)).sort().reverse();
}

export async function backupState() {
  const backups = await Promise.all(
    (await names()).map(async (name) => {
      const { size, mtime } = await stat(path.join(folder, name));
      return { name, size, createdAt: mtime.toISOString() };
    })
  );
  return { running, lastError, backups };
}

function planNight() {
  const next = new Date();
  next.setHours(HOUR, 0, 0, 0);
  if (next <= new Date()) next.setDate(next.getDate() + 1);
  setTimeout(() => {
    try {
      startBackup();
    } catch (error) {
      console.error('the nightly backup was left out:', error.message);
    }
    planNight();
  }, next - new Date());
}
planNight();
