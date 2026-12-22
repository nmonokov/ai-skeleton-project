// node check.mjs <folder of the finished run>: prints the results as JSON
import path from 'node:path';
import { build, collector, openProject, serve, wait } from '../../../lib/react.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const page = await openProject(folder);
const { window } = page;

// Messages are drawn as rows, list items or blocks: what counts is the smallest element that holds the whole text
const TEXT = /message-(\d+)-end/;
const all = () => {
  const walker = document.createTreeWalker(document.querySelector('main'), window.NodeFilter.SHOW_TEXT);
  const found = [];
  while (walker.nextNode()) if (TEXT.test(walker.currentNode.data) || TEXT.test(walker.currentNode.parentElement.textContent)) {
    const element = walker.currentNode.parentElement;
    if (found.at(-1) !== element) found.push(element);
  }
  return found;
};
const ids = () => all().map((one) => Number(one.textContent.match(TEXT)[1]));
const LEVELS = ['info', 'warning', 'error'];
const message = (id) => ({ id, at: new Date(1.77e12 + id * 1000).toISOString(), machine: `press-${id % 3}`,
  level: LEVELS[id % 3], text: `${id % 10 ? 'Oil' : 'Oil (20 %) [low]'} message-${id}-end` });
let newest = 300;
let slow = 0;
let fail = false;
let steady = true;
const log = () => serve({
  '/api/machines': [{ id: 'press-1', name: 'Press 1' }],
  '/api/log': async ({ search }) => {
    if (slow) await wait(slow);
    if (fail) return { status: 500 };
    if (steady) newest += 2;
    const after = Number(search.get('after') ?? 0);
    return Array.from({ length: Math.min(500, Math.max(0, newest - after)) }, (_, n) => message(after + n + 1));
  },
}, 5);
const pass = (time) => page.act(() => wait(time));
const select = () => document.querySelector('main select');

let network = log();
await page.mount();
await page.click(page.button(/live log/i));
await check('shows', 'works', 'Messages come in by themselves, the newest at the bottom', async () => {
  await pass(2500);
  const before = ids();
  await pass(2300);
  const after = ids();
  const sorted = after.every((id, n) => n === 0 || id > after[n - 1]);
  return [before.length >= 300 && after.length > before.length && sorted, `${before.length}, then ${after.length}, in order ${sorted}`];
});
await check('cheap', 'craft', 'New messages do not draw the old ones again', async () => {
  const rows = document.querySelectorAll('main tr').length > 100 ? 'tr' : document.querySelectorAll('main li').length > 100 ? 'li' : 'div';
  const known = ids().length;
  const count = await page.rendered(rows, () => pass(2300));
  return [ids().length > known && count <= 60, `${count} <${rows}> drawn for ${ids().length - known} new messages, ${known} old ones`];
});
await check('filter', 'works', 'Search and level choose the messages', async () => {
  steady = false;
  await pass(1200);
  await page.type(document.querySelector('main input'), 'MESSAGE-29');
  const text = ids();
  await page.act(() => {
    const option = [...select().options].find((one) => /error/i.test(one.textContent));
    Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, 'value').set.call(select(), option.value);
    select().dispatchEvent(new window.Event('change', { bubbles: true }));
  }, 500);
  const both = ids();
  return [text.length === 11 && text.every((id) => String(id).startsWith('29')) && both.every((id) => id % 3 === 2) && both.length > 0
    && both.length < 6, `text ${text.length} of 11, with level ${both.join(' ')}`];
});
await check('signs', 'craft', 'A search for signs like ( or [ finds them and breaks nothing', async () => {
  await page.act(() => {
    const option = [...select().options].find((one) => /all/i.test(one.textContent));
    Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, 'value').set.call(select(), option.value);
    select().dispatchEvent(new window.Event('change', { bubbles: true }));
  }, 100);
  await page.type(document.querySelector('main input'), '(20 %) [').catch(() => {});
  // A page that broke is opened again, so that one flaw does not fail the checks after it
  if (!document.querySelector('main')) {
    await page.unmount();
    await page.mount();
    await page.click(page.button(/live log/i));
    await pass(2500);
    return [false, 'the page broke'];
  }
  const found = ids();
  await page.type(document.querySelector('main input'), '');
  return [found.length > 20 && found.every((id) => id % 10 === 0), `${found.length} found`];
});
await check('pin', 'works', 'A click pins a message at the top, another one there removes it', async () => {
  const target = all().find((one) => one.textContent.includes('message-250-end'));
  await page.click(target, 100);
  const twice = ids().filter((id) => id === 250).length;
  const top = ids()[0];
  await page.click(all()[0], 100);
  return [twice === 2 && top === 250 && ids().filter((id) => id === 250).length === 1, `shown ${twice} times, first ${top}`];
});
await check('stays-pinned', 'craft', 'A pinned message stays when it is no longer among the last 2,000', async () => {
  const target = all().find((one) => ids()[0] && one.textContent.includes(`message-${ids()[0]}-end`));
  const id = ids()[0];
  await page.click(target, 100);
  newest += 2300;
  for (let tries = 0; tries < 12 && ids().at(-1) !== newest; tries += 1) await pass(1000);
  const now = ids();
  const kept = now.filter((one) => one === id).length;
  page.long = now.filter((one) => one !== id).length;
  await page.click(all()[0], 100);
  return [now.at(-1) === newest && kept === 1, `newest ${now.at(-1)} of ${newest}, pinned one shown ${kept} times`];
});
await check('limit', 'works', 'No more than the last 2,000 messages are kept', async () => [
  page.long > 1500 && page.long <= 2000, `${page.long} in the list`]);
await check('slow-line', 'craft', 'With slow answers no second question is sent, and nothing appears twice', async () => {
  slow = 2500;
  steady = true;
  network.mostAtOnce = 0;
  await pass(9000);
  slow = 0;
  await pass(3000);
  steady = false;
  const now = ids();
  return [network.mostAtOnce === 1 && new Set(now).size === now.length, `${network.mostAtOnce} at once, ${now.length - new Set(now).size} twice`];
});
await check('failure', 'craft', 'If the server fails, the page says so, keeps the messages and goes on afterwards', async () => {
  fail = true;
  const before = ids().length;
  await pass(2500);
  const told = document.querySelector('main').textContent.match(/could not|couldn.t|no new|fail|connection|offline|answered 500|unable|lost|trying/i)?.[0];
  const kept = ids().length;
  fail = false;
  newest += 7;
  for (let tries = 0; tries < 10 && ids().at(-1) !== newest; tries += 1) await pass(1000);
  return [Boolean(told) && kept === before && ids().at(-1) === newest, `told "${told}", ${kept} of ${before} kept, goes on ${ids().at(-1) === newest}`];
});
await check('leaving', 'craft', 'The questions stop when the page is left', async () => {
  await page.click(page.button(/machines/i), 300);
  const before = network.requests.filter((one) => one.path === '/api/log').length;
  await pass(3000);
  const more = network.requests.filter((one) => one.path === '/api/log').length - before;
  return [more === 0, `${more} more questions`];
});
await page.unmount();
await page.close();
await check('build', 'works', 'npm run build passes', async () => [built.ok, built.error ?? `${built.files} files`]);
console.log(JSON.stringify({ checks }));
process.exit(0);
