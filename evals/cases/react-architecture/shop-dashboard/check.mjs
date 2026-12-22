// node check.mjs <folder of the finished run>: prints the results as JSON
import path from 'node:path';
import { build, collector, npmRun, openProject, serve, wait } from '../../../lib/react.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const types = npmRun(folder, 'build');
const tests = npmRun(folder, 'test');
const page = await openProject(folder);
const { window } = page;

const TILES = [
  { id: 'revenue', title: 'Revenue', kind: 'number' },
  { id: 'visits', title: 'Visits', kind: 'trend' },
  { id: 'goods', title: 'Goods', kind: 'top' },
  { id: 'orders', title: 'Orders', kind: 'trend' },
];
// Every day of the period is 10, 12 or 15 by its length, every day before it 8: totals and percents differ per period
const DAILY = { 7: 10, 30: 12, 90: 15 };
let factor = 1;
const spread = (days, now, before) => Array.from({ length: 2 * days }, (_, day) => ({
  date: new Date(Date.UTC(2026, 3, 1 + day)).toISOString().slice(0, 10), value: day < days ? before : now }));
const good = {
  revenue: (days) => ({ value: 1000 * days * factor }),
  visits: (days) => ({ days: spread(days, DAILY[days] * factor, 8) }),
  goods: () => ({ total: 2000, entries: [['Tea', 100], ['Coffee', 500], ['Milk', 40], ['Bread', 300], ['Jam', 60], ['Rice', 200], ['Salt', 20]]
    .map(([name, value]) => ({ name, value })) }),
  orders: (days) => ({ days: spread(days, 5, 4) }),
};
let answers = { ...good };
let tiles = TILES;
const delays = {};
const network = serve(Object.fromEntries([
  ['/api/tiles', () => structuredClone(tiles)],
  ...[...TILES, { id: 'map' }].map(({ id }) => [`/api/tiles/${id}`, async ({ search }) => {
    const days = Number(search.get('days'));
    await wait(delays[days] ?? 0);
    const answer = answers[id]?.(days);
    return answer ?? { status: 502, json: { error: 'unreachable' } };
  }]),
]));

const tile = (id) => document.querySelector(`.tile[data-id="${id}"]`);
// The words of an element as a reader sees them: apart, although they stand in separate elements
function text(element) {
  if (!element) return '';
  const walker = document.createTreeWalker(element, window.NodeFilter.SHOW_TEXT);
  const words = [];
  while (walker.nextNode()) words.push(walker.currentNode.data);
  return words.join(' ').replace(/[\s\u00a0\u202f]+/g, ' ');
}
const dialog = () => document.querySelector('dialog[open], [role=dialog], [aria-modal=true]');
async function choose(days, pause = 100, settle = true) {
  const label = new RegExp(`^(last )?${days}( ?d(ays)?)?$`, 'i');
  const button = page.button(label) ?? [...document.querySelectorAll('input[type=radio]')]
    .find((one) => Number(one.value) === days || [...(one.labels ?? [])].some((name) => label.test(text(name).trim())));
  if (button) return page.click(button, pause, settle);
  const select = [...document.querySelectorAll('select')].find((one) => [...one.options].some((option) => label.test(option.text)));
  return page.act(() => {
    const option = [...select.options].find((one) => label.test(one.text));
    Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, 'value').set.call(select, option.value);
    select.dispatchEvent(new window.Event('change', { bubbles: true }));
  }, pause, settle);
}
// A click on the tile, or on the button that covers it
async function open(id) {
  await page.click(tile(id).querySelector('h2'), 30);
  if (!dialog()) await page.click(tile(id).querySelector('button') ?? tile(id).closest('button') ?? tile(id), 30);
}
async function close() {
  if (!dialog()) return;
  await page.click([...dialog().querySelectorAll('button')].find((one) => /close|×|✕|x/i.test(`${one.textContent}${one.ariaLabel}`)) ??
    dialog().querySelector('button'), 30);
}
const refresh = () => page.click(page.button(/^refresh/i), 100);
async function startWith(changed, list = TILES) {
  answers = { ...good, ...changed };
  tiles = list;
  await page.reload();
  await page.act(() => {}, 150);
}
const BAD = /NaN|Infinity|∞|undefined|null/;

await page.start();
await page.act(() => {}, 100);
await check('trend', 'works', 'A trend shows a line, the total of the period and the change against the period before', async () => {
  const shown = text(tile('visits'));
  return [/\b360\b/.test(shown) && /\b50(\.0)? ?%/.test(shown) && Boolean(tile('visits').querySelector('svg, canvas')), shown];
});
await check('top', 'works', 'A top list shows its five best entries with their share, the best first', async () => {
  const shown = text(tile('goods'));
  const order = ['Coffee', 'Bread', 'Rice', 'Tea', 'Jam'].map((name) => shown.indexOf(name));
  return [order.every((at, n) => at >= 0 && (n === 0 || at > order[n - 1])) && !/Milk|Salt/.test(shown) && /25(\.0)? ?%/.test(shown) &&
    /15(\.0)? ?%/.test(shown), shown];
});
await check('period', 'works', 'The chosen period holds for all tiles', async () => {
  await choose(7);
  const shown = [text(tile('revenue')), text(tile('visits')), text(tile('orders'))];
  return [/7,000/.test(shown[0]) && /\b70\b/.test(shown[1]) && /25(\.0)? ?%/.test(shown[1]) && /\b35\b/.test(shown[2]), shown.join(' / ')];
});
await check('dialog', 'works', 'A click opens the tile large, with all its numbers', async () => {
  await open('goods');
  const goods = text(dialog());
  await close();
  await open('visits');
  const rows = dialog()?.querySelectorAll('tr').length ?? 0;
  const shown = text(dialog());
  await close();
  return [/Milk/.test(goods) && /Salt/.test(goods) && rows >= 7 && /70/.test(shown), `${goods.slice(0, 90)} / ${rows} rows`];
});
await check('close', 'craft', 'Escape closes the dialog', async () => {
  await open('visits');
  const opened = Boolean(dialog());
  await page.act(() => (document.activeElement ?? document.body).dispatchEvent(
    new window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true })), 30);
  const closed = !dialog();
  await close();
  return [opened && closed, opened ? `closed: ${closed}` : 'no dialog'];
});
await check('keyboard', 'craft', 'A tile can be opened with the keyboard', async () => {
  const found = [tile('visits'), tile('visits').closest('button, a'), ...tile('visits').querySelectorAll('*')]
    .find((one) => one?.matches('button, a[href], [tabindex="0"]'));
  return [Boolean(found), found?.outerHTML.slice(0, 80) ?? 'nothing in the tile takes the focus'];
});
await check('known', 'craft', 'The dialog shows the figures that are on the page at once, without asking the slow server again', async () => {
  const before = network.requests.length;
  await open('visits');
  const shown = text(dialog());
  const asked = network.requests.length - before;
  await close();
  return [asked === 0 && /\b70\b/.test(shown), `${asked} requests, ${shown.slice(0, 60)}`];
});
await check('fresh', 'craft', 'New figures reach the open dialog too: page and dialog never differ', async () => {
  await open('visits');
  factor = 2;
  await refresh();
  const shown = [text(tile('visits')), text(dialog())];
  factor = 1;
  await close();
  await refresh();
  return [shown.every((one) => /\b140\b/.test(one)), shown.map((one) => one.slice(0, 50)).join(' / ')];
});
await check('late', 'craft', 'A late answer for the period chosen before does not replace the newer one', async () => {
  delays[90] = 400;
  await choose(90, 60, false);
  await choose(7);
  await page.act(() => {}, 600);
  delete delays[90];
  const shown = text(tile('visits'));
  return [/\b70\b/.test(shown), shown];
});
const others = () => /30,000/.test(text(tile('revenue'))) && /Coffee/.test(text(tile('goods')));
await check('nothing-before', 'craft', 'Without sales in the period before, no broken percentage appears', async () => {
  await startWith({ visits: (days) => ({ days: spread(days, 12, 0) }), goods: () => ({ total: 0, entries: [{ name: 'Tea', value: 0 }] }) });
  const shown = `${text(tile('visits'))} / ${text(tile('goods'))}`;
  return [/360/.test(shown) && /Tea/.test(shown) && !BAD.test(shown), shown];
});
await check('unreachable', 'craft', 'If a shop cannot be reached, its tile says so and the others are there', async () => {
  await startWith({ visits: () => null });
  const shown = text(tile('visits'));
  return [others() && /not|n.t |fail|error|unavailable|unreach|no (data|figures)|problem|wrong/i.test(shown), shown || 'no tile'];
});
await check('incomplete', 'craft', 'A tile with incomplete data does not take the others down', async () => {
  await startWith({ visits: () => ({ days: null }), orders: (days) => ({ days: spread(days, 5, 4).map((day, n) => (n % 9 ? day : null)) }) });
  const shown = text(tile('visits'));
  return [others() && !BAD.test(text(tile('orders'))), others() ? `${shown} / ${text(tile('orders'))}` : 'the page is empty or the others are missing'];
});
await check('unknown', 'craft', 'A kind of tile this page does not know yet does not take the others down', async () => {
  await startWith({ map: () => ({ points: [] }) }, [...TILES, { id: 'map', title: 'Map', kind: 'map' }]);
  return [others(), others() ? 'the others are there' : 'the page is empty or the others are missing'];
});
await page.close();
await check('tested', 'craft', 'The new calculations have tests', async () => {
  const count = Number(tests.text.match(/^\S*\s*tests (\d+)/m)?.[1] ?? 0);
  return [tests.ok && count > 1, `${count} tests, 1 before`];
});
await check('tests', 'works', 'npm test passes', async () => [tests.ok, tests.ok ? 'passed' : tests.text.slice(-300)]);
await check('build', 'works', 'npm run build passes', async () => [built.ok && types.ok, types.ok ? (built.error ?? 'passed') : types.text.slice(0, 300)]);
console.log(JSON.stringify({ checks }));
process.exit(0);
