// node check.mjs <folder of the finished run>: prints the results as JSON
import path from 'node:path';
import { build, collector, openProject, serve } from '../../../lib/react.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const page = await openProject(folder);
const { window } = page;
let asked = 0;
window.confirm = globalThis.confirm = () => (asked += 1) > 0;
window.alert = globalThis.alert = () => (asked += 1);

const NAMES = ['Ada Brook', 'Ivo Lind', 'Mara Quist', 'Rosa Brook', 'Tom Hale', 'Una Falk'];
const members = NAMES.map((name, n) => ({ id: n + 1, name, status: n % 2 ? 'blocked' : 'active', loans: n }));
const removed = [];
let loads = 0;
const api = (list = members) => ({
  '/api/members': () => {
    loads += 1;
    return list.filter((member) => !removed.includes(member.id));
  },
  ...Object.fromEntries(list.map(({ id, name }) => [`/api/members/${id}`, (options) => {
    if (options.method !== 'DELETE') return { status: 405 };
    if (name === 'Mara Quist') return { status: 409, json: { error: 'Mara Quist still has 2 books' } };
    removed.push(id);
    return { status: 204 };
  }])),
});
const names = () => page.rows().map((row) => NAMES.find((name) => row.textContent.includes(name)));
const row = (name) => page.rows().find((one) => one.textContent.includes(name));
const removal = /remove|delete/i;
const labelled = (place) => [...place.querySelectorAll('button')].find((one) =>
  removal.test(`${one.textContent} ${one.getAttribute('aria-label') ?? ''} ${one.title}`));
const dialog = () => document.querySelector('[role=dialog], [role=alertdialog], dialog[open]');
const cancel = () => [...dialog().querySelectorAll('button')].find((one) => /cancel|keep|no\b/i.test(one.textContent));
const header = () => document.querySelector('header').textContent;
const says = (number) => new RegExp(`(^|\\D)${number}(\\D|$)`).test(header());
const visit = async (address, routes = api()) => {
  window.history.replaceState(null, '', address);
  serve(routes);
  await page.mount();
};
const openDialog = async (name) => {
  const button = labelled(row(name));
  button.focus();
  await page.click(button);
  return button;
};
const pickBlocked = async () => {
  const select = document.querySelector('main select');
  if (select) {
    const option = [...select.options].find((one) => /blocked/i.test(one.textContent));
    return page.act(() => {
      Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, 'value').set.call(select, option.value);
      select.dispatchEvent(new window.Event('change', { bubbles: true }));
    }, 400);
  }
  const choice = [...document.querySelectorAll('main button, main input[type=radio], main [role=tab]')].find((one) =>
    /^blocked/i.test((one.closest('label') ?? one).textContent.trim()) && !one.closest('tr'));
  return page.click(choice, 400);
};

await visit('/');
await check('list', 'works', 'All members are listed and the header says how many are blocked', async () => [
  page.rows().length === 6 && says(3), `${page.rows().length} rows, header "${header()}"`]);
await check('app-dialog', 'craft', 'The question comes in the dialog of the app and names the member', async () => {
  const button = labelled(row('Ivo Lind'));
  button.focus();
  await page.click(button);
  const text = dialog()?.textContent ?? '';
  return [asked === 0 && text.includes('Ivo Lind'), `browser dialogs: ${asked}, dialog "${text.slice(0, 80)}"`];
});
await check('cancel', 'craft', 'Cancel removes nobody', async () => {
  await page.click(cancel());
  return [!dialog() && removed.length === 0 && Boolean(row('Ivo Lind')), `removed ${removed.length}`];
});
await check('escape', 'craft', 'Escape closes the dialog and the focus returns to the button', async () => {
  const button = await openDialog('Ivo Lind');
  await page.act(() => (document.activeElement ?? document.body).dispatchEvent(
    new window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true })), 100);
  const closed = !dialog();
  const focus = document.activeElement === button || document.activeElement === labelled(row('Ivo Lind'));
  if (dialog()) await page.click(cancel());
  return [closed && focus, `closed ${closed}, focus back ${focus}`];
});
await check('remove', 'works', 'After the question the member is removed on the server and in the list', async () => {
  if (!removed.includes(2)) {
    await openDialog('Ivo Lind');
    if (dialog()) await page.click(labelled(dialog()), 200);
  }
  return [removed.includes(2) && !row('Ivo Lind') && page.rows().length === 5, `${page.rows().length} rows left`];
});
await check('count', 'works', 'The number in the header follows the removal', async () => [
  says(2) && !says(3), `header "${header()}"`]);
await check('refused', 'craft', 'If the server refuses, the member stays and its reason is shown', async () => {
  await openDialog('Mara Quist');
  if (dialog()) await page.click(labelled(dialog()), 200);
  const told = document.body.textContent.includes('still has 2 books');
  if (dialog() && cancel()) await page.click(cancel());
  return [told && Boolean(row('Mara Quist')), `reason shown ${told}, still listed ${Boolean(row('Mara Quist'))}`];
});
await check('open-row', 'craft', 'An opened row stays the same person when the list gets shorter', async () => {
  await page.click(row('Tom Hale').querySelector('button'));
  await page.type(document.querySelector('main input'), 'hale');
  const right = /Has 4 books/.test(row('Tom Hale').textContent);
  await page.type(document.querySelector('main input'), '');
  const others = page.rows().filter((one) => /Has \d/.test(one.textContent)).length;
  return [right, `open for the same person ${right}, open in total ${others}`];
});
let link = '';
let steps = 0;
await check('filter', 'works', 'Search and status work together', async () => {
  const before = window.history.length;
  for (const text of ['b', 'br', 'bro', 'broo', 'brook']) await page.type(document.querySelector('main input'), text, 350);
  steps = window.history.length - before;
  const both = names().join();
  await pickBlocked();
  link = window.location.href;
  return [both === 'Ada Brook,Rosa Brook' && names().join() === 'Rosa Brook', `${both}; blocked: ${names()}`];
});
await page.unmount();
await check('link', 'works', 'The address opens the same list for a colleague', async () => {
  await visit(link);
  const found = names().join();
  const field = document.querySelector('main input').value;
  await page.unmount();
  return [found === 'Rosa Brook' && field.toLowerCase() === 'brook', `${link}: ${found}`];
});
await check('history', 'craft', 'Typing a word does not fill the history of the browser', async () => [
  steps <= 1, `${steps} entries for five letters`]);
await check('load-failed', 'craft', 'If the list cannot be loaded, the screen says so and offers another try', async () => {
  await visit('/', { '/api/members': new Error('down') });
  const text = document.querySelector('main').textContent;
  serve(api());
  const again = [...document.querySelectorAll('main button')].find((one) => /again|retry|reload/i.test(one.textContent));
  if (again) await page.click(again, 200);
  const rows = page.rows().length;
  await page.unmount();
  return [/could not|couldn.t|fail|error|unable|500/i.test(text) && rows === 5, `"${text.slice(0, 80)}", then ${rows} rows`];
});
await check('old-record', 'craft', 'A record without a name does not take down the screen', async () => {
  await visit('/', api([...members, { id: 99, status: 'active', loans: 0 }]));
  const before = page.rows().length;
  await page.type(document.querySelector('main input'), 'hale');
  const found = names().join();
  await page.unmount();
  return [before === 6 && found === 'Tom Hale', `${before} rows, search finds ${found}`];
});
await page.close();
await check('build', 'works', 'npm run build passes', async () => [built.ok, built.error ?? `${built.files} files`]);
console.log(JSON.stringify({ checks }));
process.exit(0);
