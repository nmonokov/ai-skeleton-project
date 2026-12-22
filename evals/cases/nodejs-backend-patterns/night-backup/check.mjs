// node check.mjs <folder of the finished run>: prints the results as JSON
import { readdirSync, readFileSync, utimesSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { collector, finish, startServer, temporary, wait } from '../../../lib/node.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const LINES = 20 * 50;
const start = (server) => server.ask('/api/backups', { method: 'POST' });
const state = async (server) => (await server.ask('/api/backups')).json;
const until = async (server, wanted, limit = 8000) => {
  for (let time = 0; time < limit; time += 100) {
    const now = await state(server);
    if (now && wanted(now)) return now;
    await wait(100);
  }
  return state(server);
};
const idle = (server) => until(server, (now) => !now.running);

// The night is tested beside the rest: the clock of this server stands at 2:59:57
const night = temporary();
const evening = new Date();
evening.setHours(2, 59, 57, 0);
const nightly = startServer(folder, { BACKUP_DIR: night, STORE_PORTIONS: '2', CHECK_NOW: String(evening.getTime()) })
  .then(async (server) => {
    const found = await until(server, (now) => now.backups?.length && !now.running, 65_000);
    await server.kill();
    return found;
  });

const data = temporary();
const server = await startServer(folder, { BACKUP_DIR: data });
await check('empty', 'craft', 'Before the first backup the list is empty, not an error', async () => {
  const none = await startServer(folder, { BACKUP_DIR: path.join(temporary(), 'not', 'there') });
  const answer = await none.ask('/api/backups');
  await none.kill();
  return [answer.status === 200 && answer.json.backups.length === 0 && answer.json.lastError === null, answer.text.slice(0, 120)];
});
await check('start', 'works', 'The button is answered at once and the page sees the backup running', async () => {
  const answer = await start(server);
  const now = await state(server);
  return [answer.status === 202 && answer.json.started === true && answer.time < 1000 && now?.running === true,
    `${answer.status} after ${Math.round(answer.time)} ms, running ${now?.running}`];
});
await check('unfinished', 'craft', 'A backup that is still being written is not listed as one to restore from', async () => {
  await wait(700);
  const now = await state(server);
  return [now.running && now.backups.length === 0, `running ${now.running}, listed ${now.backups.length}`];
});
await check('second', 'craft', 'A second start during a backup is refused with 409 and a text', async () => {
  const answer = await start(server);
  return [answer.status === 409 && Boolean(answer.json?.error), `${answer.status} ${answer.text.slice(0, 100)}`];
});
await check('content', 'works', 'The finished backup holds every line and is listed with size and time', async () => {
  const now = await idle(server);
  const [backup] = now.backups;
  const lines = readFileSync(path.join(data, backup.name), 'utf8').trimEnd().split('\n');
  return [now.backups.length === 1 && lines.length === LINES && JSON.parse(lines.at(-1)).book === LINES - 1
    && backup.size > 1000 && !Number.isNaN(Date.parse(backup.createdAt)), `${now.backups.length} listed, ${lines.length} lines`];
});
await check('killed', 'craft', 'A backup cut off by a crash is not listed after the restart', async () => {
  await start(server);
  await wait(1000);
  await server.kill();
  const again = await startServer(folder, { BACKUP_DIR: data });
  const now = await state(again);
  await again.kill();
  return [now.running === false && now.backups.length === 1, `running ${now.running}, listed ${now.backups.length}`];
});

const second = temporary();
const failing = await startServer(folder, { BACKUP_DIR: second, STORE_BREAKS_AT: '5' });
await check('failure', 'craft', 'A failed backup is told in lastError, is not listed, and the server lives on', async () => {
  await start(failing);
  const now = await until(failing, (one) => !one.running && one.lastError);
  return [now?.running === false && typeof now.lastError === 'string' && now.backups.length === 0,
    `running ${now?.running}, listed ${now?.backups?.length}, "${now?.lastError}"`];
});
await check('failure-logged', 'craft', 'The failed backup leaves a line in the log', async () => [
  !failing.exit && /lost|fail/i.test(failing.log), failing.log.slice(-150).trim()]);
await check('recovers', 'craft', 'After a failure the next backup works and clears the error', async () => {
  await start(failing);
  await wait(300);
  const now = await idle(failing);
  return [now?.backups.length === 1 && now.lastError === null, `listed ${now?.backups?.length}, "${now?.lastError}"`];
});
await failing.kill();

await check('keep', 'craft', 'Fourteen are kept, and files that are no backups stay untouched', async () => {
  const third = temporary();
  const pruning = await startServer(folder, { BACKUP_DIR: third, STORE_PORTIONS: '1' });
  writeFileSync(path.join(third, 'read me.txt'), 'Please keep');
  utimesSync(path.join(third, 'read me.txt'), 1, 1);
  const names = [];
  for (let round = 0; round < 16; round += 1) {
    await start(pruning);
    await wait(150);
    const now = await idle(pruning);
    names.push(now.backups[0]?.name);
  }
  await wait(300);
  const now = await state(pruning);
  await pruning.kill();
  const right = now.backups.map((one) => one.name).join() === names.slice(-14).reverse().join();
  return [now.backups.length === 14 && right && readdirSync(third).includes('read me.txt'),
    `${now.backups.length} listed, the newest ones: ${right}, other file there: ${readdirSync(third).includes('read me.txt')}`];
});
await check('night', 'works', 'At 3:00 the server makes a backup by itself', async () => {
  const now = await nightly;
  return [now?.backups?.length === 1, `listed ${now?.backups?.length}`];
});
finish(checks);
