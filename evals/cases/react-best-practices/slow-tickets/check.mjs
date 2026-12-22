// node check.mjs <folder of the finished run>: prints the results as JSON
import path from 'node:path';
import { build, catchDownloads, collector, countReads, openProject, serve } from '../../../lib/react.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const page = await openProject(folder);
const caught = catchDownloads();

const AGENTS = 40;
const TICKETS = 400;
const start = Date.parse('2026-01-01T00:00:00Z');
const agents = countReads(
  Array.from({ length: AGENTS }, (_, n) => ({ id: `a${n}`, name: `Agent ${n}x` })),
  'id'
);
const tickets = Array.from({ length: TICKETS }, (_, n) => ({
  id: n + 1,
  title: n % 40 === 0 ? `Printer (new) jams ${n}` : `Login fails ${n}`,
  agentId: n % 7 === 0 ? null : `a${n % AGENTS}`,
  updatedAt: new Date(start + ((n * 7919) % TICKETS) * 3_600_000).toISOString(),
}));
const newest = tickets.reduce((a, b) => (a.updatedAt > b.updatedAt ? a : b));

let answer = tickets;
const log = serve({ '/api/me': { name: 'Rosa' }, '/api/agents': () => agents.objects, '/api/tickets': () => answer });
const search = () => document.querySelector('input[type=search]');
const count = () => document.querySelector('.count').textContent.replace(/\s+/g, ' ').trim();
const tick = (row) => row.querySelector('input[type=checkbox]');
const resize = (width) =>
  page.act(() => {
    page.window.innerWidth = width;
    page.window.dispatchEvent(new page.window.Event('resize'));
  }, 250);
let storageReads = 0;
const getItem = page.window.Storage.prototype.getItem;
page.window.Storage.prototype.getItem = function counted(key) {
  storageReads += 1;
  return getItem.call(this, key);
};

page.window.innerWidth = 1200;
await page.mount();

// What the screen shows and does
await check('list', 'works', 'All tickets are shown, the newest first, with agent and time as before', async () => {
  const row = page.rows()[0];
  const agent = newest.agentId === null ? 'nobody' : `Agent ${newest.agentId.slice(1)}x`;
  const cells = [...row.cells].map((cell) => cell.textContent);
  const time = new Date(newest.updatedAt).toLocaleString('en-GB', { timeZone: 'UTC' });
  return [
    page.rows().length === TICKETS && cells[1] === newest.title && cells[2] === agent && cells[3] === time,
    `${page.rows().length} rows, first: ${cells.join(' | ')}`,
  ];
});
await check('search', 'works', 'The search finds titles and agents and marks the found text', async () => {
  await page.type(search(), '(NEW)');
  const titles = [page.rows().length, document.querySelectorAll('mark').length, document.querySelector('mark')?.textContent];
  await page.type(search(), 'agent 3x');
  const byAgent = page.rows().length;
  const expected = tickets.filter((ticket) => ticket.agentId === 'a3').length;
  await page.type(search(), '');
  return [
    titles.join() === '10,10,(new)' && byAgent === expected && page.rows().length === TICKETS,
    `titles ${titles.join(' ')}, agent ${byAgent} of ${expected}, cleared ${page.rows().length}`,
  ];
});
await check('ticks', 'works', 'Ticks can be set and removed, are counted, and survive a search', async () => {
  await page.click(tick(page.rows()[0]));
  await page.click(tick(page.rows()[5]));
  const two = count();
  await page.type(search(), 'printer');
  await page.type(search(), '');
  const still = tick(page.rows()[0]).checked && page.rows()[5].className.includes('selected');
  await page.click(tick(page.rows()[0]));
  await page.click(tick(page.rows()[5]));
  return [
    two === `${TICKETS} tickets, 2 selected` && still && count() === `${TICKETS} tickets, 0 selected`,
    `"${two}", kept: ${still}, "${count()}"`,
  ];
});
await check('hide-agents', 'works', 'Hiding the agents works at once and is remembered', async () => {
  await page.click(page.button(/hide agents/i));
  const hidden = document.querySelectorAll('td.agent').length;
  await page.unmount();
  await page.mount();
  const remembered = document.querySelectorAll('td.agent').length;
  await page.click(page.button(/show agents/i));
  const shown = document.querySelectorAll('td.agent').length;
  return [hidden === 0 && remembered === 0 && shown === TICKETS, `hidden ${hidden}, opened again ${remembered}, shown ${shown}`];
});
await check('narrow', 'works', 'The narrow layout still starts below 800 pixels', async () => {
  const states = [];
  for (const width of [800, 799, 1200]) {
    await resize(width);
    states.push(document.querySelector('.tickets').classList.contains('narrow'));
  }
  return [states.join() === 'false,true,false', `800, 799, 1200: ${states.join(' ')}`];
});
await check('refresh', 'works', 'Refresh shows changed tickets, and the search finds their new text', async () => {
  answer = tickets.map((ticket) => (ticket.id === 8 ? { ...ticket, title: 'Coffee machine leaks', agentId: 'a1' } : ticket));
  await page.click(page.button(/refresh/i), 300);
  const shown = page.rows().some((row) => row.textContent.includes('Coffee machine leaks'));
  await page.type(search(), 'coffee');
  const found = page.rows().length;
  const agent = page.rows()[0]?.querySelector('.agent')?.textContent;
  await page.type(search(), '');
  return [shown && found === 1 && agent === 'Agent 1x', `shown ${shown}, found ${found}, agent ${agent}`];
});

// What was slow
await check('tick-cost', 'craft', 'One tick renders a few rows, not all', async () => {
  const rows = await page.rendered('tr', () => page.click(tick(page.rows()[3])));
  return [tick(page.rows()[3]).checked && rows <= TICKETS / 10, `${rows} of ${TICKETS} rows`];
});
await check('resize-cost', 'craft', 'Dragging the window edge renders no rows while the layout stays the same', async () => {
  const rows = await page.rendered('tr', async () => {
    for (const width of [1190, 1180, 1170, 1160, 1150]) await resize(width);
  });
  return [rows <= TICKETS / 10, `${rows} rows during 5 steps`];
});
await check('lookup-cost', 'craft', 'A key press does not search the agent list for every ticket', async () => {
  agents.reads = 0;
  await page.type(search(), 'l');
  const limit = AGENTS * 20;
  return [agents.reads <= limit, `${agents.reads} reads of agent.id, limit ${limit}`];
});
await check('storage-cost', 'craft', 'A key press does not read the stored settings for every row', async () => {
  storageReads = 0;
  await page.type(search(), 'lo');
  return [storageReads <= 5, `${storageReads} reads`];
});
await check('first-load', 'craft', 'exceljs is not part of what everybody loads at the start', async () => [
  built.ok && !built.first.includes('xl/workbook.xml'),
  `${Math.round(built.first.length / 1024)} KB at the start`,
]);
await page.unmount();
log.mostAtOnce = 0;
await check('parallel', 'craft', 'The three requests at the start run at the same time', async () => {
  await page.mount();
  return [log.mostAtOnce >= 3, `at most ${log.mostAtOnce} requests at once`];
});
await check('report', 'works', 'The report is still saved under the name that was typed', async () => {
  await page.click(page.button(/^report$/i), 400);
  await page.type(document.querySelector('[role=dialog] input'), 'Week 12');
  await page.click(page.button(/^save$/i), 1500);
  const gone = document.querySelector('[role=dialog]') === null;
  return [caught.name === 'Week 12.xlsx' && caught.blob.size > 1000 && gone, `${caught.name}, closed: ${gone}`];
});
await check('build', 'works', 'npm run build passes', async () => [built.ok, built.error ?? `${built.files} files`]);

await page.unmount();
await page.close();
console.log(JSON.stringify({ checks }));
process.exit(0);
