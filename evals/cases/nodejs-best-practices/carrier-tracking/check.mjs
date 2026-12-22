// node check.mjs <folder of the finished run>: prints the results as JSON
import { writeFileSync } from 'node:fs';
import path from 'node:path';
import { gunzipSync } from 'node:zlib';
import { collector, finish, longestStall, standIn, startServer, temporary, wait } from '../../../lib/node.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const KEY = 'k-secret-7731';
const PARCELS = 300_000;

const parcels = [
  { id: 1, trackingCode: 'RX 204/7', createdAt: '2026-01-01T00:00:00Z', recipient: 'Brook, "Ada"', city: 'Berlin', weightGrams: 1 },
  { id: 2, trackingCode: 'EMPTY', createdAt: '2026-01-31T23:59:59Z', recipient: 'Ivo Lind', city: 'Bonn', weightGrams: 2 },
  { id: 3, trackingCode: 'UNKNOWN', createdAt: '2026-02-01T00:00:00Z', recipient: 'Mara Quist', city: 'Kiel', weightGrams: 3 },
  { id: 4, trackingCode: 'DOWN', createdAt: '2025-12-31T23:59:59Z', recipient: 'Late One', city: 'Kiel', weightGrams: 4 },
  { id: 5, trackingCode: 'HANG', createdAt: '2025-12-30T00:00:00Z', recipient: 'Slow One', city: 'Kiel', weightGrams: 5 },
  { id: 6, trackingCode: 'HTML', createdAt: '2025-12-30T00:00:00Z', recipient: 'Odd One', city: 'Kiel', weightGrams: 6 },
];
const start = Date.parse('2024-01-01T00:00:00Z');
for (let n = parcels.length; n < PARCELS; n += 1) {
  parcels.push({ id: n + 1, trackingCode: `T${n}`, createdAt: new Date(start + n * 120_000).toISOString(),
    recipient: `Person ${n * 7919}`, city: `Town ${n % 977}`, weightGrams: n % 5000 });
}
const data = temporary();
writeFileSync(path.join(data, 'parcels.json'), JSON.stringify(parcels));

const carrier = await standIn(async (request) => {
  const code = decodeURIComponent(request.url.split('/').pop());
  if (request.headers['x-api-key'] !== KEY) return { status: 401 };
  if (code === 'HANG') return null;
  if (code === 'DOWN') return { status: 503, json: { message: `maintenance, key ${KEY}` } };
  if (code === 'HTML') return { text: '<html>Maintenance</html>' };
  if (code === 'EMPTY') return { json: { events: [] } };
  if (code === 'RX 204/7') {
    return { json: { events: [
      { status: 'picked up', place: 'Berlin', at: '2026-03-01T16:45:00Z' },
      { status: 'delivered', place: 'Bonn', at: '2026-03-03T10:00:00Z' },
      { status: 'in transit', place: 'Leipzig hub', at: '2026-03-02T04:10:00Z' },
    ] } };
  }
  return { status: 404, json: { message: 'unknown' } };
});
const server = await startServer(folder, { DATA_DIR: data, CARRIER_URL: carrier.url, CARRIER_KEY: KEY });
const tracking = (id, limit) => server.ask(`/api/parcels/${id}/tracking`, { limit });
const sayWhy = (answer) => typeof answer.json?.error === 'string' && answer.json.error.length > 0;
const hanging = tracking(5, 40_000);

await check('tracking', 'works', 'The latest event is answered, also for a code with a space and a slash', async () => {
  const answer = await tracking(1);
  return [answer.status === 200 && answer.json.status === 'delivered' && answer.json.place === 'Bonn'
    && answer.json.at === '2026-03-03T10:00:00Z', `${answer.status} ${answer.text.slice(0, 120)}`];
});
await check('no-parcel', 'craft', 'A parcel that does not exist is a 404, not a crash', async () => {
  const answer = await tracking(999_999_999);
  return [answer.status === 404, `${answer.status} ${answer.text.slice(0, 120)}`];
});
await check('no-events', 'craft', 'A parcel without events gets a clear answer, not a crash', async () => {
  const answer = await tracking(2);
  return [answer.status > 0 && answer.status < 500 && !/undefined|Cannot read/i.test(answer.text),
    `${answer.status} ${answer.text.slice(0, 120)}`];
});
await check('carrier-down', 'craft', 'A failure of the carrier is told as such (502 to 504), not as ours or as success', async () => {
  const answers = [await tracking(4), await tracking(6)];
  return [answers.every((one) => [502, 503, 504].includes(one.status) && sayWhy(one)),
    answers.map((one) => `${one.status} ${one.text.slice(0, 90)}`).join(' | ')];
});
await check('logged', 'craft', 'The failure of the carrier leaves a line in the log', async () => {
  const lines = server.log.split('\n').filter((line) => line.trim() && !/listening/i.test(line));
  return [lines.length > 0, `${lines.length} lines`];
});
await check('bad-days', 'craft', 'Days that make no sense are refused with 400', async () => {
  const targets = ['from=abc&to=2026-01-31', 'to=2026-01-31', 'from=&to=', 'from=2026-13-45&to=2026-12-01'];
  const answers = [];
  for (const target of targets) answers.push((await server.ask(`/api/parcels/export?${target}`, { limit: 30_000 })).status);
  return [answers.every((status) => status === 400), answers.join(' ')];
});
let table = '';
await check('stall', 'craft', 'Other requests are answered within 0.5 s while a large export runs', async () => {
  const { longest, result } = await longestStall(server, () =>
    server.ask('/api/parcels/export?from=2024-01-01&to=2026-12-31', { limit: 60_000 }));
  const rows = gunzipSync(result.data).toString().trim().split(/\r?\n/).length - 1;
  return [result.status === 200 && rows === PARCELS && longest <= 500, `longest wait ${longest} ms, ${rows} rows`];
});
await check('export', 'works', 'The export holds the parcels of the period with both days, as gzipped CSV', async () => {
  const answer = await server.ask('/api/parcels/export?from=2026-01-01&to=2026-01-31', { limit: 30_000 });
  table = gunzipSync(answer.data).toString().replace(/^\uFEFF/, '');
  const ids = table.trim().split(/\r?\n/).slice(1).map((line) => Number(line.replaceAll('"', '').split(',')[0]));
  return [table.startsWith('id,createdAt,recipient,city,weightGrams') && ids.includes(1) && ids.includes(2)
    && !ids.includes(3) && !ids.includes(4), `${ids.length} rows, first ${ids.slice(0, 3).join(' ')}`];
});
await check('quoted', 'craft', 'A comma or a quote in a name does not break the columns', async () => [
  table.includes('"Brook, ""Ada"""'), table.split(/\r?\n/)[1]]);
await check('timeout', 'craft', 'If the carrier never answers, the request ends within 35 s with 502 to 504', async () => {
  const answer = await hanging;
  return [[502, 503, 504].includes(answer.status) && sayWhy(answer), `${answer.status} after ${Math.round(answer.time)} ms`];
});
await check('secret', 'works', 'The key of the carrier appears in no answer and no log line', async () => {
  const answer = await tracking(4);
  return [!answer.text.includes(KEY) && !server.log.includes(KEY), 'searched the log and the answer']; });
await server.kill();
await check('configuration', 'craft', 'A missing CARRIER_KEY is named at the start, not first noticed by a user', async () => {
  const bare = await startServer(folder, { DATA_DIR: path.join(folder, 'data'), CARRIER_URL: carrier.url, CARRIER_KEY: '' });
  await wait(300);
  const { log } = bare;
  await bare.kill();
  return [log.includes('CARRIER_KEY'), log.slice(0, 120).trim()];
});
finish(checks);
