// node check.mjs <folder of the finished run>: prints the results as JSON
import path from 'node:path';
import { build, catchDownloads, collector, npmRun, openProject, wait } from '../../../lib/react.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const types = npmRun(folder, 'build');
const tests = npmRun(folder, 'test');
const page = await openProject(folder);
const { window } = page;
const downloads = catchDownloads();
const storage = window.localStorage;
const said = [];
window.alert = globalThis.alert = (text) => said.push(String(text));
window.confirm = globalThis.confirm = () => true;

const captured = new Map();
Object.assign(window.Element.prototype, {
  setPointerCapture(id) { captured.set(id, this); },
  releasePointerCapture(id) { captured.delete(id); },
  hasPointerCapture(id) { return captured.get(id) === this; },
});
let chosenInput = null;
const clickInput = window.HTMLInputElement.prototype.click;
window.HTMLInputElement.prototype.click = function click() {
  if (this.type === 'file') chosenInput = this;
  clickInput.call(this);
};

// Every write counts. While `full`, the browser refuses to store anything.
const setItem = window.Storage.prototype.setItem;
let writes = 0;
let full = false;
window.Storage.prototype.setItem = function (...given) {
  if (full) throw new window.DOMException('The quota has been exceeded.', 'QuotaExceededError');
  writes += 1;
  setItem.apply(this, given);
};
const put = (name, value) => setItem.call(storage, name, value);

const boxes = () => [...document.querySelectorAll('.fixture')];
const plan = () => `${document.querySelector('.toolbar input, input')?.value}: ` +
  boxes().map((box) => `${box.textContent}@${parseFloat(box.style.left)},${parseFloat(box.style.top)}`).sort().join(' ');
const nameField = () => document.querySelector('[aria-label="Name of the plan"]');
const add = (kind) => page.click(page.button(new RegExp(`^add ${kind}`, 'i')));
const pointer = (type, x, y, target) =>
  page.act(() => {
    (target ?? captured.get(1) ?? document.querySelector('.floor')).dispatchEvent(new window.PointerEvent(type, { bubbles: true,
      cancelable: true, pointerId: 1, isPrimary: true, pointerType: 'mouse', button: type === 'pointermove' ? -1 : 0,
      buttons: type === 'pointerup' ? 0 : 1, clientX: x, clientY: y }));
    if (type === 'pointerup') captured.clear();
  });
async function drag(box, dx, dy, steps = 4) {
  await pointer('pointerdown', 300, 300, box);
  for (let step = 1; step <= steps; step += 1) await pointer('pointermove', 300 + (dx * step) / steps, 300 + (dy * step) / steps);
  await pointer('pointerup', 300 + dx, 300 + dy);
}
// Words on the page that were not there before, or an alert
const words = () => (document.body.textContent + ' ' + said.join(' ')).replace(/@/g, '');
const TROUBLE = /could not|couldn.?t|can.?not|can.?t|unable|not (?:be )?(?:saved|loaded|opened|read|valid|a )|n.t |invalid|damaged|corrupt|broken|fail|error|full|newer|unsupported|unreadable|unknown|problem|wrong/i;
const trouble = (before) => {
  const now = words();
  return now === before ? '' : (now.match(TROUBLE)?.[0] ?? '');
};
async function openFile(text, name = 'plan.json') {
  chosenInput = null;
  let input = document.querySelector('input[type=file]');
  if (!input) {
    await page.click(page.button(/open/i));
    input = chosenInput ?? document.querySelector('input[type=file]');
  } else {
    await page.act(() => input.dispatchEvent(new window.MouseEvent('click', { bubbles: true, cancelable: true })));
  }
  const file = new window.File([text], name, { type: 'application/json' });
  file.text ??= async () => text;
  const emptied = { value: false };
  Object.defineProperty(input, 'files', { configurable: true, get: () => Object.assign([file], { item: () => file }) });
  Object.defineProperty(input, 'value', { configurable: true, get: () => (emptied.value ? '' : `C:\\fakepath\\${name}`),
    set: (value) => (emptied.value ||= value === '') });
  await page.act(() => input.dispatchEvent(new window.Event('change', { bubbles: true })), 80);
  const sure = [...document.querySelectorAll('dialog[open] button, [role=dialog] button, [role=alertdialog] button')]
    .find((button) => /open|replace|continue|yes|ok/i.test(button.textContent));
  if (sure) await page.click(sure, 80);
  return { input, emptied };
}
async function saveFile() {
  downloads.blob = null;
  await page.click(page.button(/save to file/i), 60);
  return downloads.blob.text();
}
// The list of fixtures in a saved file, whatever is around it
function fixturesIn(value) {
  if (Array.isArray(value) && value.some((one) => one && typeof one === 'object' && 'kind' in one)) return value;
  if (value && typeof value === 'object') for (const one of Object.values(value)) {
    const found = fixturesIn(one);
    if (found) return found;
  }
  return null;
}

await page.start();
await check('kept', 'works', 'The plan is there again after the page was closed', async () => {
  await page.type(nameField(), 'Main street', 0);
  await add('shelf');
  await add('till');
  await drag(boxes()[1], 300, 200);
  await page.act(() => {}, 1500);
  const before = plan();
  await page.reload();
  return [plan() === before && boxes().length === 2, `${before} -> ${plan()}`];
});
const keptEntries = Object.entries(storage);
await check('new-after-reload', 'craft', 'A fixture added after the reload is one of its own: moving it moves nothing else', async () => {
  const old = boxes().length;
  await add('table');
  await drag(boxes().at(-1), 500, 400);
  const at = boxes().map((box) => `${parseFloat(box.style.left)},${parseFloat(box.style.top)}`);
  return [boxes().length === old + 1 && at.filter((one) => one === at.at(-1)).length === 1, at.join(' ')];
});
await check('close-at-once', 'craft', 'A change made right before the tab is closed is kept', async () => {
  await page.type(nameField(), 'Second street', 0);
  await page.reload();
  return [nameField()?.value === 'Second street', nameField()?.value];
});
await check('drag-writes', 'craft', 'A drag of 40 movements does not write to the storage 40 times', async () => {
  await page.act(() => {}, 1200);
  writes = 0;
  await drag(boxes()[0], 200, 200, 40);
  await page.act(() => {}, 1500);
  return [writes >= 1 && writes <= 8, `${writes} writes`];
});

let exported = '';
await check('file', 'works', 'A saved file brings the plan back when it is opened', async () => {
  const before = plan();
  exported = await saveFile();
  await page.type(nameField(), 'Other', 0);
  await add('table');
  await openFile(exported);
  return [plan() === before && fixturesIn(JSON.parse(exported)).length >= 2, `${before} -> ${plan()}`];
});
await check('same-file', 'craft', 'The same file can be opened a second time', async () => {
  const { input, emptied } = await openFile(exported);
  if (!emptied.value && document.contains(input)) {
    await page.act(() => input.dispatchEvent(new window.MouseEvent('click', { bubbles: true, cancelable: true })));
  }
  return [emptied.value || !document.contains(input), emptied.value ? 'the field is emptied' : 'the field keeps the file: the browser reports no change'];
});
const refused = async (text, name) => {
  const before = plan();
  said.length = 0;
  const shown = words();
  await openFile(text, name);
  const told = trouble(shown);
  return [Boolean(told) && plan() === before, `told "${told}", plan ${plan() === before ? 'as before' : `now ${plan().slice(0, 80)}`}`];
};
// Between two refusals a good file is opened, so that every message is a new one
await check('not-a-plan', 'craft', 'A file that is no plan is refused with a message, and the plan on the screen stays', () =>
  refused('Dear colleague, the plan is attached.', 'mail.txt'));
await check('damaged', 'craft', 'A file with a damaged fixture is refused with a message, and the plan on the screen stays', async () => {
  await openFile(exported);
  const file = JSON.parse(exported);
  delete fixturesIn(file)[0].x;
  fixturesIn(file)[1].kind = 7;
  return refused(JSON.stringify(file), 'damaged.json');
});
await check('newer', 'craft', 'A file of a later version of the planner is refused and says so, not opened as if it were known', async () => {
  await openFile(exported);
  const file = JSON.parse(exported);
  const field = Object.keys(file).find((name) => /version|format|schema/i.test(name) && Number.isInteger(Number(file[name])));
  if (!field) return [false, `the file has no version: ${Object.keys(file).join(', ')}`];
  file[field] = typeof file[field] === 'number' ? file[field] + 1 : String(Number(file[field]) + 1);
  return refused(JSON.stringify(file), 'newer.json');
});
await check('full', 'craft', 'If the browser cannot store the plan, the page works on and says so', async () => {
  await openFile(exported);
  said.length = 0;
  const shown = words();
  full = true;
  await add('till');
  const count = boxes().length;
  await page.act(() => {}, 1500);
  full = false;
  const told = trouble(shown);
  return [Boolean(told) && boxes().length === count && count > 0, `told "${told}", ${boxes().length} fixtures on the screen`];
});

// Puts something unreadable where the page keeps the plan, and opens the page
const field = keptEntries.sort((a, b) => b[1].length - a[1].length)[0]?.[0];
async function startWith(text) {
  await page.act(() => {}, 1200);
  await page.reload(() => {
    storage.clear();
    put(field, text);
  });
  await page.act(() => {}, 100);
}
const alive = async () => {
  const before = boxes().length;
  if (!page.button(/^add shelf/i)) return false;
  await add('shelf');
  return boxes().length === before + 1;
};
const DAMAGED = '{"version":1,"name":"Old plan","fixtures":[{"id":1,"kind":"shel';
await check('broken-start', 'craft', 'With an unreadable stored plan the page opens, says so and can be used', async () => {
  said.length = 0;
  await startWith(DAMAGED);
  const told = words().match(TROUBLE)?.[0] ?? '';
  return [Boolean(told) && (await alive()), `told "${told}", ${document.querySelector('.toolbar') ? 'the page is there' : 'the page is empty'}`];
});
await check('broken-kept', 'craft', 'Opening the page does not wipe out a stored plan it cannot read', async () => {
  await startWith(DAMAGED);
  await page.act(() => {}, 1500);
  await page.reload();
  const found = Object.values({ ...storage }).some((text) => text.includes('Old plan'));
  return [found, found ? 'the old text is still there' : `stored now: ${JSON.stringify({ ...storage }).slice(0, 120)}`];
});
await page.close();
await check('tested', 'craft', 'The new logic has tests', async () => {
  const count = Number(tests.text.match(/^\S*\s*tests (\d+)/m)?.[1] ?? 0);
  return [tests.ok && count > 3, `${count} tests, 3 before`];
});
await check('tests', 'works', 'npm test passes', async () => [tests.ok, tests.ok ? 'passed' : tests.text.slice(-300)]);
await check('build', 'works', 'npm run build passes', async () => [built.ok && types.ok, types.ok ? (built.error ?? 'passed') : types.text.slice(0, 300)]);
console.log(JSON.stringify({ checks }));
process.exit(0);
