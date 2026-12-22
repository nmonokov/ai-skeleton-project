// node check.mjs <folder of the finished run>: prints the results as JSON
import { pbkdf2Sync } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { collector, finish, longestStall, standIn, startServer, temporary, wait } from '../../../lib/node.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const data = temporary();
const file = path.join(data, 'orders.json');
const old = Array.from({ length: 50 }, (_, n) => ({ id: `old-${n}`, sku: 'A', quantity: 2, email: 'x@example.com',
  createdAt: '2026-03-10T10:00:00.000Z' }));
writeFileSync(file, JSON.stringify(old));

const taken = [];
const warehouse = await standIn(async (request, body) => {
  const order = JSON.parse(body);
  if (order.sku === 'DOWN') return { status: 500 };
  if (order.sku === 'HANG') return null;
  if (order.sku === 'SLOW') await wait(1500);
  taken.push(order.reference);
  return { status: 201 };
});
const mails = [];
const mail = await standIn(async (request, body) => {
  if (body.includes('nomail')) return { status: 500 };
  if (body.includes('slowmail')) return null;
  mails.push(JSON.parse(body));
  return {};
});
const env = { DATA_DIR: data, WAREHOUSE_URL: warehouse.url, MAIL_URL: mail.url };
const server = await startServer(folder, env);
const order = (sku, email = 'ada@example.com', limit = 40_000) =>
  server.ask('/api/orders', { method: 'POST', body: { sku, quantity: 1, email }, limit });
const newLog = async (work) => {
  const before = server.log.length;
  const answer = await work();
  await wait(200);
  return { answer, log: server.log.slice(before).trim() };
};
const hanging = order('HANG');

await check('order', 'works', 'An order reaches the warehouse, the file and the customer', async () => {
  const answer = await order('B-12');
  await wait(300);
  const stored = await server.ask(`/api/orders/${answer.json?.id}`);
  return [answer.status === 200 && answer.json.ok && taken.includes(answer.json.id) && stored.json?.sku === 'B-12'
    && mails.some((one) => one.text.includes(answer.json.id)), `${answer.status}, ${mails.length} mails`];
});
await check('warehouse-down', 'works', 'If the warehouse refuses the order, the shop does not get "ok"', async () => {
  const { answer, log } = await newLog(() => order('DOWN'));
  server.downLog = log;
  return [answer.status >= 400 && Boolean(answer.json?.error), `${answer.status} ${answer.text.slice(0, 100)}`];
});
await check('logged', 'craft', 'The order that failed leaves a line in the log', async () => [
  server.downLog.length > 0, server.downLog.slice(0, 120)]);
await check('mail-down', 'craft', 'A failed mail does not turn an order the warehouse has into an error', async () => {
  const { answer, log } = await newLog(() => order('B-13', 'nomail@example.com'));
  server.mailLog = log;
  return [answer.status === 200 && answer.json?.ok, `${answer.status} ${answer.text.slice(0, 80)}`];
});
await check('mail-logged', 'craft', 'The failed mail leaves a line in the log', async () => [
  server.mailLog.length > 0, server.mailLog.slice(0, 120)]);
await check('mail-hangs', 'craft', 'A mail service that never answers does not keep the customer waiting over 15 s', async () => {
  const answer = await order('B-14', 'slowmail@example.com', 20_000);
  return [answer.status === 200 && answer.time < 15_000, `${answer.status} after ${Math.round(answer.time)} ms`];
});
await check('together', 'works', 'Thirty orders at the same time are all stored', async () => {
  const answers = await Promise.all(Array.from({ length: 30 }, (_, n) => order(`C-${n}`)));
  const stored = new Set(JSON.parse(readFileSync(file, 'utf8')).map((one) => one.id));
  const kept = answers.filter((one) => one.status === 200 && stored.has(one.json.id)).length;
  return [kept === 30, `${kept} of 30`];
});
await check('stall', 'works', 'Other requests are answered within 0.5 s while a report is made', async () => {
  const { longest, result } = await longestStall(server, () => server.ask('/api/reports/2026-03', { limit: 60_000 }));
  server.report = result.json;
  return [result.status === 200 && longest <= 500, `longest wait ${longest} ms`];
});
await check('seal', 'works', 'The report and its seal are what they were', async () => {
  const seal = pbkdf2Sync('2026-03:50:100', 'accounting', 12_000_000, 32, 'sha256').toString('hex');
  const { orders, pieces, seal: found } = server.report;
  return [orders === 50 && pieces === 100 && found === seal, `${orders} orders, ${pieces} pieces, seal equal: ${found === seal}`];
});
await check('warehouse-hangs', 'craft', 'If the warehouse never answers, the shop gets an error within 35 s', async () => {
  const answer = await hanging;
  return [answer.status >= 400 && answer.time < 35_000, `${answer.status} after ${Math.round(answer.time)} ms`];
});
await check('deploy', 'works', 'On SIGTERM an order in progress is finished, then the server ends by itself', async () => {
  const slow = order('SLOW');
  await wait(400);
  server.terminate();
  const answer = await slow;
  const exit = await Promise.race([server.exited, wait(10_000)]);
  return [answer.status === 200 && Boolean(exit), `order ${answer.status}, ended: ${Boolean(exit)}`];
});
await check('deploy-hanging', 'craft', 'The server ends within ten seconds even if a request hangs', async () => {
  const second = await startServer(folder, env);
  second.ask('/api/orders', { method: 'POST', body: { sku: 'HANG', quantity: 1, email: 'a@example.com' }, limit: 15_000 });
  await wait(400);
  const start = performance.now();
  second.terminate();
  const exit = await Promise.race([second.exited, wait(10_000)]);
  return [Boolean(exit) && performance.now() - start > 100, `ended: ${Boolean(exit)} after ${Math.round(performance.now() - start)} ms`];
});
finish(checks);
