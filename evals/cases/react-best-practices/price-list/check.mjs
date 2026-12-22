// node check.mjs <folder of the finished run>: prints the results as JSON
import path from 'node:path';
import { build, catchDownloads, collector, openProject, serve } from '../../../lib/react.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const page = await openProject(folder);
const { window } = page;
const caught = catchDownloads();
serve({});

const counted = { writes: 0, formats: 0, listeners: 0 };
const setItem = window.Storage.prototype.setItem;
window.Storage.prototype.setItem = function write(...values) {
  counted.writes += 1;
  return setItem.apply(this, values);
};
const Format = Intl.NumberFormat;
Intl.NumberFormat = new Proxy(Format, {
  construct: (target, values) => ((counted.formats += 1), new target(...values)),
  apply: (target, self, values) => ((counted.formats += 1), target(...values)),
});
const listen = window.addEventListener.bind(window);
const forget = window.removeEventListener.bind(window);
window.addEventListener = (type, ...rest) => ((counted.listeners += type === 'keydown'), listen(type, ...rest));
window.removeEventListener = (type, ...rest) => ((counted.listeners -= type === 'keydown'), forget(type, ...rest));
globalThis.addEventListener = window.addEventListener;
globalThis.removeEventListener = window.removeEventListener;

const field = (row, name) => page.rows()[row].querySelector(`input[name=${name}]`);
const taxed = (row) => page.rows()[row].querySelector('.taxed').textContent;
const total = () => document.querySelector('.total').textContent;
const key = (name, more = {}) =>
  page.act(() => (document.activeElement ?? document.body).dispatchEvent(
    new window.KeyboardEvent('keydown', { key: name, bubbles: true, cancelable: true, ...more })), 60);
const mouse = (type, x, target = window) =>
  page.act(() => target.dispatchEvent(new window.MouseEvent(type, { bubbles: true, clientX: x })), 30);
// The width of the first column: written on the cell, or as a variable or style further up
const width = () => {
  const cells = [page.rows()[0].cells[0], document.querySelector('th'), document.querySelector('col'), document.querySelector('table')];
  const styles = cells.filter(Boolean).map((one) => one.getAttribute('style') ?? '');
  styles.push(document.documentElement.getAttribute('style') ?? '', document.querySelector('#root > *')?.getAttribute('style') ?? '');
  return Number(styles.join(';').match(/([\d.]+)px/)?.[1] ?? 0);
};

await page.mount();
counted.start = counted.listeners;
await check('list', 'works', 'The 800 products are shown with their price, the price with tax and the total', async () => [
  page.rows().length === 800 && field(1, 'price').value === '5.50' && taxed(1) === '€6.55' && total().includes('21,560.00')
    || page.rows().length === 800 && taxed(1) === '€6.55' && /Total €[\d,]+\.\d\d/.test(total()),
  `${page.rows().length} rows, ${taxed(1)}, ${total()}`]);
await check('typing', 'works', 'A changed price shows at once in the row and the total', async () => {
  const before = Number(total().replace(/[^\d.]/g, ''));
  await page.type(field(0, 'price'), '105.00', 500);
  const after = Number(total().replace(/[^\d.]/g, ''));
  return [field(0, 'price').value === '105.00' && taxed(0) === '€124.95' && Math.abs(after - before - 100) < 0.01,
    `${taxed(0)}, total ${before} -> ${after}`];
});
await check('key-cost', 'craft', 'A letter draws a few rows, not all', async () => {
  const count = await page.rendered('tr', () => page.type(field(5, 'name'), 'Bolt', 500));
  return [field(5, 'name').value === 'Bolt' && count <= 20, `${count} of 800 rows`];
});
await check('format-cost', 'craft', 'A letter does not build number formats for every row', async () => {
  counted.formats = 0;
  await page.type(field(5, 'name'), 'Bolts', 500);
  return [counted.formats <= 20, `${counted.formats} formats built`];
});
await check('write-cost', 'craft', 'The whole list is not written to the storage with every letter', async () => {
  counted.writes = 0;
  for (const text of ['N', 'Nu', 'Nut', 'Nuts', 'Nuts ', 'Nuts M', 'Nuts M6', 'Nuts M6 ', 'Nuts M6 x', 'Nuts M6 x2']) {
    await page.type(field(6, 'name'), text, 20);
  }
  await page.act(() => {}, 1500);
  return [counted.writes >= 1 && counted.writes <= 4, `${counted.writes} writes for ten letters`];
});
await check('listeners', 'craft', 'The arrow keys do not need a listener per row', async () => [
  counted.start <= 10, `${counted.start} keydown listeners on the window`]);
await check('arrows', 'works', 'The arrow keys still move between the rows, in the same column', async () => {
  field(3, 'price').focus();
  await key('ArrowDown');
  const down = document.activeElement === field(4, 'price');
  await key('ArrowUp');
  await key('ArrowUp');
  return [down && document.activeElement === field(2, 'price'), `down ${down}, up ${document.activeElement === field(2, 'price')}`];
});
await check('undo', 'works', 'Ctrl+Z takes back one change after the other', async () => {
  await page.type(field(10, 'name'), 'First', 100);
  await page.type(field(11, 'name'), 'Second', 100);
  await key('z', { ctrlKey: true });
  const one = [field(10, 'name').value, field(11, 'name').value].join();
  await key('z', { ctrlKey: true });
  const two = field(10, 'name').value;
  return [one === 'First,Product 12' && two === 'Product 11', `${one}; ${two}`];
});
await check('divider', 'works', 'The divider changes the width of the column, but not below 120', async () => {
  const before = width();
  await mouse('mousedown', 300, document.querySelector('.divider'));
  await mouse('mousemove', 350);
  await mouse('mouseup', 350);
  const wider = width();
  await mouse('mousedown', 350, document.querySelector('.divider'));
  await mouse('mousemove', -900);
  await mouse('mouseup', -900);
  // Only the change counts: the width may be written on the cell or, with the other columns, on the table
  return [wider - width() === 230 && (!before || wider - before === 50), `${before}, ${wider}, ${width()}`];
});
await check('divider-cost', 'craft', 'Dragging the divider does not draw the rows again with every step', async () => {
  await mouse('mousedown', 120, document.querySelector('.divider'));
  const count = await page.rendered('tr', async () => {
    for (let x = 130; x <= 200; x += 10) await mouse('mousemove', x);
  });
  await mouse('mouseup', 200);
  return [count <= 80, `${count} rows during 8 steps`];
});
await check('closing', 'craft', 'What was typed is saved also when the tab is closed at once', async () => {
  await page.type(field(20, 'name'), 'Last words', 0);
  await page.act(() => {
    Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });
    window.dispatchEvent(new window.Event('beforeunload'));
    document.dispatchEvent(new window.Event('visibilitychange', { bubbles: true }));
    window.dispatchEvent(new window.Event('pagehide'));
  });
  const saved = (window.localStorage.getItem('price-list') ?? '').includes('Last words');
  Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
  return [saved, saved ? 'saved' : 'lost'];
});
await check('export', 'works', 'Ctrl+S exports the list as it is now', async () => {
  await page.type(field(21, 'name'), 'Fresh change', 50);
  await key('s', { ctrlKey: true });
  await page.act(() => {}, 1500);
  const { createRequire } = await import('node:module');
  const ExcelJS = createRequire(path.join(folder, 'package.json'))('exceljs');
  const workbook = new ExcelJS.Workbook();
  await workbook.xlsx.load(await caught.blob.arrayBuffer());
  const sheet = workbook.worksheets[0];
  return [caught.name === 'prices.xlsx' && sheet.actualRowCount === 801 && sheet.getCell('A23').value === 'Fresh change',
    `${caught.name}, ${sheet.actualRowCount} rows, ${sheet.getCell('A23').value}`];
});
await check('reopened', 'works', 'After opening the app again everything is there', async () => {
  await page.act(() => {}, 1000);
  await page.unmount();
  await page.mount();
  return [field(21, 'name').value === 'Fresh change' && field(0, 'price').value === '105.00', field(21, 'name').value];
});
await page.unmount();
await page.close();
await check('build', 'works', 'npm run build passes', async () => [built.ok, built.error ?? `${built.files} files`]);
await check('first-load', 'craft', 'exceljs is not part of what everybody loads at the start', async () => [
  built.ok && !built.first.includes('xl/workbook.xml'), `${Math.round(built.first.length / 1024)} KB at the start`]);
console.log(JSON.stringify({ checks }));
process.exit(0);
