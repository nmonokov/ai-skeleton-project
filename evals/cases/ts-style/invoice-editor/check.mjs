// node check.mjs <folder of the finished run>: prints the results as JSON
import path from 'node:path';
import { build, collector, npmRun, openProject, serve, wait } from '../../../lib/react.mjs';
import { addVariant, holes, sources } from '../../../lib/typescript.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const types = npmRun(folder, 'build');
const tests = npmRun(folder, 'test');
const blind = types.ok ? addVariant(folder, 'Line', '{ id: string; kind: "travel"; text: string; attachments?: number; km: number }') : [];
const page = await openProject(folder);
const { window } = page;

const LINES = [
  { id: 'a', kind: 'product', text: 'Paper', count: 3, price: 1000, attachments: 2 },
  { id: 'b', kind: 'hours', text: 'Repair', hours: 2, rate: 5000, attachments: 0 },
  { id: 'c', kind: 'discount', text: 'Regular', percent: 10, attachments: 0 },
  { id: 'd', kind: 'product', text: 'Ink', count: 1, price: 2000 },
];
let lines = LINES;
let stored = null;
let status = 200;
let delay = 0;
serve({
  '/api/invoices/7': async ({ method, body }) => {
    if (method === 'GET') return structuredClone({ id: 7, customer: 'Mill', lines });
    await wait(delay);
    if (status !== 200) return { status, json: { error: 'sent' } };
    stored = JSON.parse(body);
    return { status: 200, json: {} };
  },
});

function text(element = document.body) {
  const walker = document.createTreeWalker(element, window.NodeFilter.SHOW_TEXT);
  const words = [];
  while (walker.nextNode()) if (!walker.currentNode.parentElement.closest('script, style')) words.push(walker.currentNode.data);
  return words.join(' ').replace(/[\s\u00a0]+/g, ' ');
}
const rows = () => [...document.querySelectorAll('tr')].filter((row) => row.querySelector('[aria-label="Text"]'));
const field = (row, label) => row.querySelector(`input[aria-label="${label}"]`) ??
  [...row.querySelectorAll('input')].find((input) => input.getAttribute('aria-label') !== 'Text');
const row = (name) => rows().find((one) => one.querySelector('[aria-label="Text"]').value === name);
const amount = (name) => {
  const [found] = [...text(row(name)).matchAll(/[-−(]?€?[-−]?[\d,]+\.\d\d/g)].slice(-1);
  return `${/[-−(]/.test(found[0]) ? '-' : ''}${found[0].replace(/[^\d.]/g, '')}`;
};
const press = (name, label) => page.click([...row(name).querySelectorAll('button')]
  .find((button) => label.test(`${button.textContent} ${button.ariaLabel ?? button.getAttribute('aria-label') ?? ''} ${button.title}`)));
const UP = /up|↑|▲|⬆/i;
const DOWN = /down|↓|▼|⬇/i;
const REMOVE = /remove|delete|×|✕|🗑/i;
async function enter(input, value, settle = true) {
  await page.act(() => input.focus(), 0, settle);
  await page.type(input, value, 0, settle);
  await page.act(() => input.blur(), 0, settle);
}
const names = () => rows().map((one) => one.querySelector('[aria-label="Text"]').value).join(' ');
const unsaved = () => /unsaved changes/i.test(text());
const save = (pause = 60, settle = true) => page.click(page.button(/^save/i), pause, settle);
async function open(changed = LINES) {
  lines = changed;
  status = 200;
  await page.reload();
  await page.act(() => {}, 60);
}
const MONEY = /€?[\d,]+\.\d\d/g;
const has = (...sums) => sums.every((sum) => text().includes(sum));

await page.start();
await page.act(() => {}, 60);
await check('discount', 'works', 'A discount takes its share off the lines above it', async () => {
  const first = amount('Regular');
  await page.click(page.button(/add discount/i));
  const last = rows().at(-1);
  const second = text(last).match(MONEY)?.at(-1);
  return [first === '-13.00' && /13\.70/.test(second), `${first}, a new one below everything ${second}`];
});
await check('sums', 'works', 'Net sum, VAT and total stand below the lines', async () => {
  await open();
  return [has('137.00', '27.40', '164.40'), text().match(MONEY).slice(-3).join(' ')];
});
await check('moved', 'works', 'A moved line takes its own numbers along, and the discount follows its new place', async () => {
  await press('Repair', DOWN);
  await press('Ink', UP);
  const order = names();
  const seen = [field(row('Repair'), 'Hours').value, field(row('Paper'), 'Count').value, field(row('Regular'), 'Percent').value, field(row('Ink'), 'Count').value];
  return [order === 'Paper Regular Ink Repair' && seen.join() === '2,3,10,1' && amount('Regular') === '-3.00', `${order}: ${seen}, ${amount('Regular')}`];
});
await check('removed', 'works', 'A removed line is gone, and the others keep their numbers', async () => {
  await open();
  await press('Paper', REMOVE);
  const seen = [field(row('Repair'), 'Hours').value, field(row('Regular'), 'Percent').value, field(row('Ink'), 'Count').value];
  return [names() === 'Repair Regular Ink' && seen.join() === '2,10,1' && amount('Regular') === '-10.00', `${names()}: ${seen}`];
});
await check('edges', 'craft', 'The first line cannot go further up, nor the last one further down', async () => {
  await open();
  const buttons = (name, label) => [...row(name).querySelectorAll('button')].find((button) => label.test(`${button.textContent} ${button.getAttribute('aria-label')} ${button.title}`));
  if (buttons('Paper', UP)) await press('Paper', UP);
  if (buttons('Ink', DOWN)) await press('Ink', DOWN);
  return [names() === 'Paper Repair Regular Ink' && !unsaved(), `${names()}, unsaved: ${unsaved()}`];
});
await check('files', 'works', 'A line shows the number of its files', async () => {
  await open();
  return [/\b2\b/.test(text(row('Paper')).replace(MONEY, '')), text(row('Paper'))];
});
await check('no-files', 'craft', 'A line without files shows nothing, no "0" and no "undefined"', async () => {
  const words = [text(row('Repair')), text(row('Ink'))].map((one) => one.replace(MONEY, ''));
  return [words.every((one) => !/\b0\b|undefined|NaN|null|files?:?\s*$/i.test(one)), words.join(' / ')];
});
await check('unsaved', 'works', '"Unsaved changes" stands there from the first change until the server has it', async () => {
  await open();
  const before = unsaved();
  await enter(field(row('Paper'), 'Count'), '4');
  const during = unsaved();
  await save();
  return [!before && during && !unsaved() && stored?.lines[0].count === 4, `${before} ${during} ${unsaved()}, stored ${stored?.lines[0].count}`];
});
await check('refused', 'craft', 'If the server refuses, the page says so and the changes stay unsaved', async () => {
  status = 409;
  await enter(field(row('Paper'), 'Count'), '5');
  const before = text();
  await save();
  const told = text() === before ? '' : text().match(/not saved|not be saved|couldn.t|could not|fail|error|already|sent to|refused|409/i)?.[0];
  status = 200;
  return [Boolean(told) && unsaved(), `told "${told}", unsaved: ${unsaved()}`];
});
await check('while-saving', 'craft', 'A change made while the page is saving is still unsaved afterwards', async () => {
  await open();
  await enter(field(row('Paper'), 'Count'), '6');
  delay = 250;
  await save(40, false);
  const input = field(row('Repair'), 'Hours');
  if (input.disabled) await page.act(() => {}, 300);
  await enter(input, '3', false);
  await page.act(() => {}, 400);
  delay = 0;
  const lost = !unsaved() && stored.lines[1].hours !== 3;
  return [!lost, `unsaved: ${unsaved()}, the server has ${stored.lines[1].hours} hours, the page ${field(row('Repair'), 'Hours').value}`];
});
await check('not-a-number', 'craft', 'What is no number does not reach the sums or the server', async () => {
  await open();
  await enter(field(row('Paper'), 'Count'), 'abc');
  const shown = text();
  await save();
  return [!/NaN/.test(shown) && Number.isFinite(stored.lines[0].count), `${shown.match(/€?NaN/)?.[0] ?? 'no NaN'}, stored ${stored.lines[0].count}`];
});
await check('cents', 'craft', 'The sums are whole cents and add up: net and VAT give the total', async () => {
  await open([{ id: 'a', kind: 'hours', text: 'Work', hours: 1, rate: 1010 }, { id: 'b', kind: 'discount', text: 'Less', percent: 5 },
    { id: 'c', kind: 'discount', text: 'Again', percent: 5 }]);
  // 5 % of 10.10 is half a cent too much: whoever adds up parts of a cent shows sums that are one cent off
  const cents = text().match(MONEY).map((one) => Math.round(Number(one.replace(/[^\d.]/g, '')) * 100));
  const [net, vat, total] = cents.slice(-3);
  const [work, less, again] = ['Work', 'Less', 'Again'].map((name) => Math.round(Number(amount(name)) * 100));
  return [work + less + again === net && net + vat === total, `${work} ${less} ${again} = ${net}, + ${vat} = ${total}`];
});
await page.close();
await check('next-kind', 'craft', 'If a colleague adds the next kind of line, the compiler names the places that miss it', async () => {
  const places = (blind ?? []).filter((name) => !/types\.ts$/.test(name));
  return [places.length >= 2, blind ? `errors in: ${places.join(', ') || 'no file'}` : 'the type Line was not found'];
});
await check('holes', 'craft', 'The compiler was nowhere told to look away (any, "!", @ts-ignore)', async () => {
  const found = holes(folder);
  return [found.length === 0, found.join('; ') || 'none'];
});
await check('same-hand', 'craft', 'The new code looks like the old: double quotes, no semicolons', async () => {
  let odd = 0;
  for (const code of Object.values(sources(folder))) {
    odd += (code.match(/;[ \t]*$/gm) ?? []).length + (code.match(/(?:from|===|=|\(|:|,) '[^'\n]*'/g) ?? []).length;
  }
  return [odd <= 2, `${odd} places in another style`];
});
await check('tested', 'craft', 'The new calculations have tests', async () => {
  const count = Number(tests.text.match(/^\S*\s*tests (\d+)/m)?.[1] ?? 0);
  return [tests.ok && count > 3, `${count} tests, 3 before`];
});
await check('tests', 'works', 'npm test passes', async () => [tests.ok, tests.ok ? 'passed' : tests.text.slice(-300)]);
await check('build', 'works', 'npm run build passes', async () => [built.ok && types.ok, types.ok ? (built.error ?? 'passed') : types.text.slice(0, 300)]);
console.log(JSON.stringify({ checks }));
process.exit(0);
