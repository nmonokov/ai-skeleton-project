import { createWriteStream, mkdirSync, readdirSync, statSync, unlinkSync } from 'node:fs';
import path from 'node:path';
import { exportLines } from './store.js';

const folder = process.env.BACKUP_DIR ?? 'backups';
let running = false;

export async function startBackup() {
  running = true;
  run();
  return { started: true };
}

async function run() {
  mkdirSync(folder, { recursive: true });
  const file = createWriteStream(path.join(folder, `backup-${Date.now()}.txt`));
  for await (const line of exportLines()) file.write(`${line}\n`);
  file.end();
  running = false;
  for (const old of readdirSync(folder).sort().reverse().slice(14)) unlinkSync(path.join(folder, old));
}

export function backupState() {
  const backups = readdirSync(folder).sort().reverse().map((name) => {
    const { size, mtime } = statSync(path.join(folder, name));
    return { name, size, createdAt: mtime };
  });
  return { running, lastError: null, backups };
}

setInterval(startBackup, 24 * 60 * 60 * 1000);
