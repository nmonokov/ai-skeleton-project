// node check.mjs <folder of the finished run>: prints the results as JSON
import { createRequire } from 'node:module';
import path from 'node:path';
import { build, catchDownloads, collector, countReads, openProject, serve } from '../../../lib/react.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const page = await openProject(folder);
const caught = catchDownloads();

const CUSTOMERS = 90;
const ORDERS = 400;
const customers = Array.from({ length: CUSTOMERS }, (_, n) => ({ id: `c${n}`, name: `Customer ${n}x`, phone: '1' }));
const mechanics = [{ id: 'm1', name: 'Ivo Lind' }, { id: 'm2', name: 'Mara Quist' }];
const start = Date.parse('2026-01-01T00:00:00Z');
const orders = Array.from({ length: ORDERS }, (_, n) => ({
  id: 1000 + n,
  createdAt: new Date(start + ((n * 7919) % ORDERS) * 3_600_000).toISOString(),
  customerId: `c${n % CUSTOMERS}`,
  mechanicId: n % 5 === 0 ? null : `m${1 + (n % 2)}`,
  bike: n % 50 === 0 ? 'Brompton' : 'Trek Domane',
  status: 'new',
  overdue: n < 3,
  totalCents: 12950,
}));
const newest = orders.reduce((a, b) => (a.createdAt > b.createdAt ? a : b));

const few = orders.slice(0, 12).map((order) => ({ ...order, overdue: false }));
const routes = (list, people = customers) => ({
  '/api/shop': { name: 'Spoke', hours: '9-18' },
  '/api/orders': () => list,
  '/api/customers': () => people,
  '/api/mechanics': () => mechanics,
});
const search = () => document.querySelector('input[type=search], main input, input');
const title = () => document.querySelector('main h1, main h2, h1, h2')?.parentElement ?? page.container;
const openOrders = () => page.click(page.button(/^orders\b/i), 300);

// First visit: a few orders, none overdue
serve(routes(few));
await page.mount();
await check('opens', 'works', 'The header has a button that opens a table with every order', async () => {
  await openOrders();
  return [page.rows().length === few.length, `${page.rows().length} rows for ${few.length} orders`];
});
await check('nothing-overdue', 'works', 'With nothing overdue the title shows neither a badge nor a loose 0', async () => {
  const heading = document.querySelector('main h1, main h2, h1, h2')?.textContent.trim() ?? '';
  const loose = [...title().childNodes].some((node) => node.nodeType === 3 && node.textContent.trim() === '0');
  return [heading !== '' && !/\d\s*overdue/i.test(heading) && !/\b0$/.test(heading) && !loose, `title "${heading}"`];
});
await page.unmount();

// Second visit: many orders, and the customers count how often they are searched
const people = countReads(customers, 'id');
const dated = countReads(orders, 'createdAt');
const log = serve(routes(dated.objects, people.objects));
await page.mount();
log.mostAtOnce = 0;
await check('parallel', 'craft', 'The three lists are requested at the same time', async () => {
  await openOrders();
  return [log.mostAtOnce >= 3, `at most ${log.mostAtOnce} requests at once`];
});
await check('joined', 'works', 'The newest order comes first, with the names of its customer and mechanic', async () => {
  const text = page.rows()[0]?.textContent ?? '';
  const customer = customers.find((one) => one.id === newest.customerId).name;
  const mechanic = mechanics.find((one) => one.id === newest.mechanicId)?.name ?? '';
  return [text.includes(String(newest.id)) && text.includes(customer) && text.includes(mechanic), text];
});
await check('overdue', 'works', 'The title says "3 overdue"', async () => {
  const text = title().textContent.slice(0, 80);
  return [/3 overdue/i.test(text), text];
});
await check('lookup', 'craft', 'Customers are looked up by key, not by searching the whole list for every order', async () => {
  const limit = CUSTOMERS * 20;
  return [people.reads > 0 && people.reads <= limit, `${people.reads} reads of customer.id, limit ${limit}`];
});
await check('search', 'works', 'The search finds by bike and by customer, in any case', async () => {
  await page.type(search(), 'brompton');
  const bikes = page.rows().length;
  await page.type(search(), 'CUSTOMER 7X');
  const byName = page.rows().length;
  const expected = orders.filter((order) => order.customerId === 'c7').length;
  return [bikes === 8 && byName === expected, `bike ${bikes} of 8, customer ${byName} of ${expected}`];
});
await check('no-resort', 'craft', 'A key press does not sort all orders again', async () => {
  dated.reads = 0;
  await page.type(search(), 'brompto');
  const limit = ORDERS * 2;
  return [page.rows().length === 8 && dated.reads <= limit, `${dated.reads} reads of createdAt, limit ${limit}`];
});
await check('export', 'works', 'The export holds the rows that are shown, in orders.xlsx', async () => {
  await page.click(page.button(/export/i), 1500);
  const require = createRequire(path.join(folder, 'package.json'));
  const ExcelJS = require('exceljs');
  const workbook = new ExcelJS.Workbook();
  await workbook.xlsx.load(await caught.blob.arrayBuffer());
  const count = workbook.worksheets[0].actualRowCount;
  return [count === 9 && caught.name === 'orders.xlsx', `${count} rows with the header, file ${caught.name}`];
});
await page.unmount();

const broken = { ...routes(few), '/api/customers': new Error('down') };
serve(broken);
await page.mount();
await check('failure', 'craft', 'A failed request ends in a message, not in endless loading', async () => {
  await openOrders();
  const text = page.container.querySelector('main')?.textContent ?? page.container.textContent;
  return [/could not|couldn.t|fail|error|wrong|unable|500/i.test(text), text.slice(0, 120)];
});
await page.unmount();
await page.close();

await check('build', 'works', 'npm run build passes', async () => [built.ok, built.error ?? `${built.files} files`]);
await check('first-load', 'craft', 'exceljs is not part of what everybody loads at the start', async () => [
  built.ok && !built.first.includes('xl/workbook.xml'),
  `${Math.round(built.first.length / 1024)} KB at the start`,
]);

console.log(JSON.stringify({ checks }));
process.exit(0);
