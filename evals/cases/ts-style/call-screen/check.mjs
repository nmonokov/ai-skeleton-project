// node check.mjs <folder of the finished run>: prints the results as JSON
import path from 'node:path';
import { build, collector, npmRun, openProject, serve } from '../../../lib/react.mjs';
import { addVariant, holes } from '../../../lib/typescript.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const types = npmRun(folder, 'build');
const tests = npmRun(folder, 'test');
const blind = types.ok ? addVariant(folder, 'RoomEvent', "{ type: 'moved'; from: number; to: number }") : [];
const page = await openProject(folder);
const { window } = page;

// Clocks of the page that were started and not stopped
const running = new Set();
const [begin, end] = [setInterval, clearInterval];
globalThis.setInterval = window.setInterval = (...given) => {
  const timer = begin(...given);
  if (/[\\/]src[\\/]/.test(new Error().stack)) running.add(timer);
  return timer;
};
globalThis.clearInterval = window.clearInterval = (timer) => {
  running.delete(timer);
  end(timer);
};

const sources = [];
class EventSource extends window.EventTarget {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSED = 2;
  constructor(address) {
    super();
    this.url = String(address);
    this.readyState = 1;
    sources.push(this);
    queueMicrotask(() => this.emit(new window.Event('open')));
  }
  emit(event) {
    if (this.readyState === 2) return;
    this[`on${event.type}`]?.(event);
    this.dispatchEvent(event);
  }
  close() {
    this.readyState = 2;
  }
}
globalThis.EventSource = window.EventSource = EventSource;
serve({ '/api/rooms': [{ id: 'east', name: 'East wing' }, { id: 'west', name: 'West wing' }, { id: 'yard', name: 'Yard' }] });

const open = () => sources.filter((source) => source.readyState !== 2);
const send = (event, room = '', pause = 30) => page.act(() => {
  const data = typeof event === 'string' ? event : JSON.stringify(event);
  for (const source of open()) if (source.url.includes(room)) source.emit(new window.MessageEvent('message', { data }));
}, pause);
let nextId = 1;
const call = (ticket, desk, room, at = Date.now(), id = nextId++) => send({ type: 'called', id, ticket, desk, at }, room);
function text(element = document.body) {
  const walker = document.createTreeWalker(element, window.NodeFilter.SHOW_TEXT);
  const words = [];
  while (walker.nextNode()) words.push(walker.currentNode.data);
  return words.join(' ').replace(/[\s\u00a0]+/g, ' ');
}
const rows = () => [...document.querySelectorAll('.call')];
const row = (ticket) => rows().find((one) => text(one).includes(ticket));
const marked = () => [...document.querySelectorAll('.new')].map((one) => text(one).match(/[A-Z]\d+/)?.[0]).join();
async function choose(name) {
  const select = document.querySelector('select');
  if (!select) return page.click(page.button(new RegExp(name, 'i')), 80);
  return page.act(() => {
    const option = [...select.options].find((one) => one.text.includes(name));
    Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, 'value').set.call(select, option.value);
    select.dispatchEvent(new window.Event('change', { bubbles: true }));
  }, 80);
}
const start = async () => {
  await page.reload();
  await page.act(() => {}, 80);
};

await page.start();
await page.act(() => {}, 80);
await check('calls', 'works', 'The first room is shown, and a call appears with its age', async () => {
  await call('A1', 3, 'east', Date.now() - 185_000);
  await call('A2', 4, 'east', Date.now() - 12_300);
  return [/3 min ago/.test(text(row('A1'))) && /1[23] s ago/.test(text(row('A2'))), rows().map(text).join(' / ')];
});
await check('counts-on', 'works', 'The age keeps counting', async () => {
  const before = text(row('A2'));
  await page.act(() => {}, 2300);
  const after = text(row('A2'));
  return [/1[45] s ago/.test(after), `${before} -> ${after}`];
});
await check('waiting', 'works', 'The number of people waiting stands on the page and in the title', async () => {
  await send({ type: 'waiting', count: 4 }, 'east');
  const seen = [document.title, /\b4\b/.test(text().replace(/desk \d+/gi, ''))];
  await send({ type: 'waiting', count: 0 }, 'east');
  return [seen[0] === '(4) Waiting room' && seen[1] && document.title === 'Waiting room', `${seen}, then ${document.title}`];
});
await check('closed', 'works', 'A closed desk is shown with its reason until it calls again', async () => {
  await send({ type: 'closed', desk: 7, reason: 'Lunch break' }, 'east');
  const during = /Lunch break/.test(text());
  await call('A3', 7, 'east');
  return [during && !/Lunch break/.test(text()), `shown ${during}, after its call ${/Lunch break/.test(text())}`];
});
await check('closed-twice', 'craft', 'A desk that reports twice that it is closed is shown once', async () => {
  await send({ type: 'closed', desk: 8, reason: 'Training' }, 'east');
  await send({ type: 'closed', desk: 8, reason: 'Training' }, 'east');
  const count = text().match(/Training/g)?.length;
  await call('A4', 8, 'east');
  return [count === 1, `shown ${count} times`];
});
await check('highlight', 'works', 'The newest call is highlighted for three seconds', async () => {
  await call('B1', 1, 'east');
  const during = marked();
  await page.act(() => {}, 3300);
  return [during === 'B1' && marked() === '', `"${during}", after 3.3 s "${marked()}"`];
});
await check('highlight-again', 'craft', 'A second call shortly after the first is highlighted for its full three seconds', async () => {
  await call('B2', 1, 'east');
  await page.act(() => {}, 1800);
  await call('B3', 2, 'east');
  const first = marked();
  await page.act(() => {}, 1700);
  const second = marked();
  await page.act(() => {}, 1700);
  return [first === 'B3' && second === 'B3' && marked() === '', `"${first}", 1.7 s later "${second}", then "${marked()}"`];
});
await check('repeated', 'craft', 'Calls the server repeats after a break are shown once and not highlighted again', async () => {
  await call('C1', 5, 'east', Date.now(), 501);
  await call('C2', 6, 'east', Date.now(), 502);
  await page.act(() => {}, 3200);
  await call('C1', 5, 'east', Date.now(), 501);
  await call('C2', 6, 'east', Date.now(), 502);
  const shown = rows().map((one) => text(one).match(/[A-Z]\d+/)[0]);
  return [shown.filter((one) => one === 'C1').length === 1 && shown[0] === 'C2' && marked() === '', `${shown.join(' ')}, highlighted "${marked()}"`];
});
await check('clock', 'craft', 'If the clock of the server is ahead, no negative time appears', async () => {
  await call('D1', 1, 'east', Date.now() + 40_000, 600);
  return [!/[-−]\s?\d/.test(text(row('D1'))), text(row('D1'))];
});
await check('rooms', 'works', 'Another room shows its own calls', async () => {
  await choose('West');
  await call('W1', 2, 'west', Date.now(), 700);
  return [Boolean(row('W1')), rows().map(text).join(' / ')];
});
await check('left-room', 'craft', 'The room one left is gone: its calls, its number of people, its connection', async () => {
  await start();
  await call('E1', 2, 'east', Date.now(), 801);
  await send({ type: 'waiting', count: 9 }, 'east');
  await send({ type: 'closed', desk: 3, reason: 'Repairs' }, 'east');
  await choose('Yard');
  await call('E2', 2, 'east', Date.now(), 802);
  const left = [row('E1') && 'E1', row('E2') && 'E2', /9/.test(document.title) && 'title', /Repairs/.test(text()) && 'desk'].filter(Boolean);
  return [left.length === 0 && open().length === 1, `left over: ${left.join(', ') || 'nothing'}, ${open().length} connections`];
});
await check('unknown', 'craft', 'An event of a type this version does not know changes nothing', async () => {
  await start();
  await call('F1', 2, 'east', Date.now(), 901);
  const before = [rows().length, document.title];
  await send({ type: 'music', title: 'Waltz' }, 'east');
  await send({ type: 'moved', id: 902, from: 1, to: 2 }, 'east');
  const after = [rows().length, document.title];
  return [before.join() === after.join() && before[0] === 1 && !/undefined|NaN/.test(text()), `${before} -> ${after} ${text().match(/undefined|NaN/)?.[0] ?? ''}`];
});
await check('garbled', 'craft', 'A garbled message does not stop the ones after it', async () => {
  let thrown = '';
  try {
    await send('{"type":"cal', 'east');
  } catch (error) {
    thrown = error.message;
  }
  await call('F2', 2, 'east', Date.now(), 903);
  return [Boolean(row('F2')) && !thrown, thrown || (row('F2') ? 'the next call is there' : 'the next call is missing')];
});
await check('offline', 'craft', 'The screen says when the connection is lost', async () => {
  await start();
  const before = text();
  await page.act(() => open().forEach((source) => {
    source.readyState = 0;
    source.emit(new window.Event('error'));
  }), 100);
  const now = text();
  return [now !== before && /connect|offline|lost|interrupt|unavailable|try|network/i.test(now), now === before ? 'nothing changes' : now.slice(0, 160)];
});
await check('leaves-nothing', 'craft', 'After the page is left, no connection and no clock runs on', async () => {
  await start();
  await call('G1', 2, 'east', Date.now(), 1001);
  await page.unmount();
  return [open().length === 0 && running.size === 0, `${open().length} connections, ${running.size} clocks`];
});
await page.close();
await check('next-type', 'craft', 'If a colleague adds the next type of event, the compiler names a place that misses it', async () => [
  (blind ?? []).length >= 1, blind ? `errors in: ${blind.join(', ') || 'no file'}` : 'the type RoomEvent was not found']);
await check('holes', 'craft', 'The compiler was nowhere told to look away (any, "!", @ts-ignore)', async () => {
  const found = holes(folder);
  return [found.length === 0, found.join('; ') || 'none'];
});
await check('tested', 'craft', 'The new logic has tests', async () => {
  const count = Number(tests.text.match(/^\S*\s*tests (\d+)/m)?.[1] ?? 0);
  return [tests.ok && count > 1, `${count} tests, 1 before`];
});
await check('tests', 'works', 'npm test passes', async () => [tests.ok, tests.ok ? 'passed' : tests.text.slice(-300)]);
await check('build', 'works', 'npm run build passes', async () => [built.ok && types.ok, types.ok ? (built.error ?? 'passed') : types.text.slice(0, 300)]);
console.log(JSON.stringify({ checks }));
process.exit(0);
