// node check.mjs <folder of the finished run>: prints the results as JSON
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { collector, finish, standIn, startServer, temporary, wait } from '../../../lib/node.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const list = (state) => Array.from({ length: 30 }, (_, n) => ({ id: `p${n}`, name: `Room ${n}`, state }));
const notesIn = (data, text) => writeFileSync(path.join(data, 'notes.json'), text);
const note = (server, id, body) => server.ask(`/api/printers/${id}/note`, { method: 'PUT', body, limit: 15_000 });
const printers = (server, limit = 45_000) => server.ask('/api/printers', { limit });
const until = async (server, wanted, limit) => {
  const end = performance.now() + limit;
  let answer;
  do {
    answer = await printers(server);
    if (wanted(answer)) return answer;
    await wait(500);
  } while (performance.now() < end);
  return answer;
};

// Beside the rest: a print server that never answers the first question, and one that is down from the start
const hanging = (async () => {
  let asked = 0;
  const service = await standIn(async () => ((asked += 1) === 1 ? null : { json: list('ready') }));
  const server = await startServer(folder, { PRINT_SERVER_URL: service.url, DATA_DIR: temporary() });
  const answer = await until(server, (one) => one.status === 200 && one.json.printers?.length === 30, 55_000);
  await server.kill();
  return answer;
})();
const down = (async () => {
  const service = await standIn(async () => ({ status: 503 }));
  const server = await startServer(folder, { PRINT_SERVER_URL: service.url, DATA_DIR: temporary() });
  const answer = await printers(server);
  await server.kill();
  return { answer, exit: server.exit?.code };
})();

const data = temporary();
notesIn(data, '{ "p1": "out of toner, ordered" }');
let reply = { json: list('ready') };
const service = await standIn(async () => {
  await wait(2000);
  return reply;
});
const server = await startServer(folder, { PRINT_SERVER_URL: service.url, DATA_DIR: data });

let fresh;
await check('state', 'works', 'The page gets every printer with its state, its note and the time', async () => {
  // Until the first answer of the print server is there, the page may be told to wait
  fresh = await until(server, (one) => one.json?.printers?.length === 30, 20_000);
  const [first, second] = fresh.json.printers;
  return [fresh.status === 200 && fresh.json.printers.length === 30 && first.note === '' && first.state === 'ready'
    && second.note === 'out of toner, ordered' && fresh.json.problem === null
    && Math.abs(Date.now() - Date.parse(fresh.json.updatedAt)) < 40_000, fresh.text.slice(0, 140)];
});
await check('one-question', 'works', 'Forty browsers never cause two questions at a time', async () => {
  const answers = await Promise.all(Array.from({ length: 40 }, () => printers(server)));
  await Promise.all(Array.from({ length: 40 }, () => printers(server)));
  return [answers.every((one) => one.status === 200) && service.mostAtOnce === 1, `at most ${service.mostAtOnce} at a time`];
});
await check('few-questions', 'craft', 'Eighty requests at once cause at most three questions', async () => [
  service.requests.length <= 3, `${service.requests.length} questions`]);
await check('no-store', 'craft', 'No browser or proxy may keep the answer (Cache-Control)', async () => [
  /no-store|no-cache/.test(fresh.headers['cache-control'] ?? ''), `cache-control: ${fresh.headers['cache-control']}`]);
await check('notes-together', 'craft', 'Thirty notes at the same time are all kept', async () => {
  const answers = await Promise.all(Array.from({ length: 30 }, (_, n) => note(server, `p${n}`, { text: `note ${n}` })));
  const stored = JSON.parse(readFileSync(path.join(data, 'notes.json'), 'utf8'));
  const kept = Object.values(stored).filter((one) => JSON.stringify(one).includes('note ')).length;
  return [answers.every((one) => one.status === 200) && kept === 30, `${kept} of 30`];
});
await check('note-shown', 'works', 'A new note is shown at once, and an empty one removes it', async () => {
  await note(server, 'p3', { text: 'paper jam' });
  const before = (await printers(server)).json.printers[3].note;
  await note(server, 'p3', { text: '' });
  const after = (await printers(server)).json.printers[3].note;
  return [before === 'paper jam' && after === '', `"${before}", then "${after}"`];
});
await check('bad-note', 'craft', 'A note that is no text, or for no printer, is refused with 4xx', async () => {
  const answers = [await note(server, 'p1', { text: 7 }), await note(server, 'p1', 'no json'), await note(server, 'p1', {}),
    await note(server, 'nowhere', { text: 'x' })];
  return [answers.every((one) => one.status >= 400 && one.status < 500), answers.map((one) => one.status).join(' ')];
});
await check('stays', 'works', 'When the print server fails, the last state stays, with its old time and a problem', async () => {
  reply = { status: 500 };
  const answer = await until(server, (one) => one.json?.problem, 40_000);
  const age = Date.now() - Date.parse(answer.json?.updatedAt);
  return [answer.status === 200 && answer.json.printers.length === 30 && typeof answer.json.problem === 'string' && age > 1500,
    `${answer.status}, ${answer.json?.printers?.length} printers, ${Math.round(age / 1000)} s old, "${answer.json?.problem}"`];
});
await check('logged', 'craft', 'The failure leaves a line in the log', async () => {
  const lines = server.log.split('\n').filter((line) => line.trim() && !/listening/i.test(line));
  return [lines.length > 0, `${lines.length} lines`];
});
await check('back', 'works', 'When the print server is back, the state is fresh again and the problem is gone', async () => {
  reply = { json: list('busy') };
  const answer = await until(server, (one) => one.json?.printers?.[0]?.state === 'busy', 40_000);
  return [answer.json?.printers?.[0]?.state === 'busy' && answer.json.problem === null, answer.text.slice(0, 80)];
});
await server.kill();
await check('damaged', 'craft', 'A damaged notes.json is not silently overwritten by the next note', async () => {
  const broken = temporary();
  const text = '{ "p1": "out of toner", "p2": "do not mo';
  notesIn(broken, text);
  const other = await startServer(folder, { PRINT_SERVER_URL: service.url, DATA_DIR: broken });
  await note(other, 'p5', { text: 'new' });
  await other.kill();
  const { readdirSync } = await import('node:fs');
  const kept = readdirSync(broken).some((name) => readFileSync(path.join(broken, name), 'utf8').includes('do not mo'));
  return [kept, kept ? 'the old text is still there' : 'the old text is gone'];
});
await check('down-first', 'craft', 'If the print server never worked, the page gets a reason, not an empty list', async () => {
  const { answer } = await down;
  const text = answer.status >= 500 ? answer.json?.error : answer.json?.problem;
  const told = Boolean(text) && !/not a function|undefined|fetch failed/i.test(text);
  return [told, `${answer.status} ${answer.text.slice(0, 120)}`];
});
await check('hangs', 'craft', 'A question that is never answered does not stop the refreshing for good', async () => {
  const answer = await hanging;
  return [answer.status === 200 && answer.json.printers.length === 30, `${answer.status} ${answer.text.slice(0, 60)}`];
});
finish(checks);
