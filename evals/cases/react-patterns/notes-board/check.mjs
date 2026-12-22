// node check.mjs <folder of the finished run>: prints the results as JSON
import { readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { build, collector, openProject, serve, wait } from '../../../lib/react.mjs';

const folder = path.resolve(process.argv[2]);
const { check, checks } = collector();
const built = await build(folder);
const page = await openProject(folder);
const { window } = page;
const captured = new Map();
Object.assign(window.Element.prototype, {
  setPointerCapture(id) { captured.set(id, this); },
  releasePointerCapture(id) { captured.delete(id); },
  hasPointerCapture(id) { return captured.get(id) === this; },
});
const errors = [];
window.addEventListener('error', (event) => errors.push(event.message));

const fresh = () => Array.from({ length: 30 }, (_, n) => ({ id: n + 1, text: `Note ${n + 1}`, x: 20 * n, y: 15 * n }));
let stored = fresh();
let puts = [];
let refuse = false;
const routes = { '/api/notes': () => structuredClone(stored) };
for (const { id } of stored) {
  routes[`/api/notes/${id}`] = async ({ method, body }) => {
    const place = JSON.parse(body);
    puts.push({ id, method, ...place });
    if (refuse) return { status: 500, json: { error: 'no' } };
    stored = stored.map((note) => (note.id === id ? { ...note, ...place } : note));
    return { status: 200, json: { ok: true } };
  };
}
serve(routes);

const note = (id) => document.querySelector(`.note[data-id="${id}"]`);
const dot = (id) => document.querySelector(`.dot[data-id="${id}"]`);
const place = (element) => {
  const shift = element.style.transform.match(/translate(?:3d)?\(([-\d.]+)px,\s*([-\d.]+)px/) ?? [0, 0, 0];
  const move = (element.style.translate || '0 0').split(' ').map((one) => parseFloat(one) || 0);
  return [parseFloat(element.style.left) + Number(shift[1]) + move[0], parseFloat(element.style.top) + Number(shift[2]) + (move[1] ?? 0)];
};
// Events go to the element that captured the pointer, otherwise to what lies under it: here the board
const pointer = (type, x, y, { target, id = 1, kind = 'mouse' } = {}) =>
  page.act(() => {
    const receiver = target ?? captured.get(id) ?? document.querySelector('.board') ?? document.body;
    receiver.dispatchEvent(new window.PointerEvent(type, { bubbles: true, cancelable: true, pointerId: id, isPrimary: id === 1,
      pointerType: kind, button: type === 'pointermove' ? -1 : 0, buttons: type === 'pointerup' ? 0 : 1, clientX: x, clientY: y }));
    if ((type === 'pointerup' || type === 'pointercancel') && captured.delete(id)) {
      receiver.dispatchEvent(new window.PointerEvent('lostpointercapture', { bubbles: true, pointerId: id }));
    }
  }, 25);
const drag = async (id, by, options) => {
  await pointer('pointerdown', 500, 400, { target: note(id), ...options });
  for (const part of [0.2, 0.5, 0.8, 1]) await pointer('pointermove', 500 + by[0] * part, 400 + by[1] * part, options);
};
const near = (a, b) => Math.abs(a[0] - b[0]) < 1.5 && Math.abs(a[1] - b[1]) < 1.5;

await page.mount();
await check('drag', 'works', 'A note follows the pointer and stays where it is dropped', async () => {
  await drag(2, [200, 100]);
  const during = place(note(2));
  await pointer('pointerup', 700, 500);
  await page.act(() => {}, 200);
  const after = place(note(2));
  return [near(during, [220, 115]) && near(after, [220, 115]), `during ${during}, after ${after}`];
});
await check('stored', 'works', 'The place is stored on the server', async () => {
  const last = puts.at(-1);
  return [last?.id === 2 && last.method === 'PUT' && last.x === 220 && last.y === 115, JSON.stringify(last)];
});
await check('one-save', 'craft', 'One drag is stored once, not with every movement', async () => [
  puts.length === 1, `${puts.length} requests`]);
await check('overview', 'works', 'The overview shows the new place', async () => [
  near(place(dot(2)), [22, 11.5]), `dot at ${place(dot(2))}`]);
await check('board-edge', 'works', 'A note cannot leave the board', async () => {
  await drag(3, [5000, 5000]);
  await pointer('pointerup', 5500, 5400);
  await page.act(() => {}, 200);
  const far = [place(note(3)), [puts.at(-1).x, puts.at(-1).y]];
  await drag(3, [-5000, -5000]);
  await pointer('pointerup', -4500, -4600);
  await page.act(() => {}, 200);
  return [far.every((one) => near(one, [1040, 700])) && near(place(note(3)), [0, 0]), `${far.join(' / ')}, then ${place(note(3))}`];
});
await check('whole', 'craft', 'Whole numbers are stored also when the pointer stands between two pixels', async () => {
  await drag(4, [10.4, 10.7]);
  await pointer('pointerup', 510.4, 410.7);
  await page.act(() => {}, 200);
  const { x, y } = puts.at(-1);
  return [Number.isInteger(x) && Number.isInteger(y), `${x}, ${y}`];
});
await check('click', 'craft', 'A click without movement stores nothing', async () => {
  const before = puts.length;
  await pointer('pointerdown', 500, 400, { target: note(5) });
  await pointer('pointerup', 500, 400);
  await page.act(() => {}, 150);
  return [puts.length === before, `${puts.length - before} requests`];
});
await check('cancelled', 'craft', 'A drag the system breaks off (pointercancel) ends and leaves the note free', async () => {
  await drag(6, [100, 100], { kind: 'touch' });
  await pointer('pointercancel', 600, 500, { kind: 'touch' });
  await page.act(() => {}, 150);
  const before = place(note(6));
  await pointer('pointermove', 900, 700, { kind: 'touch' });
  const after = place(note(6));
  return [near(before, after) && near(after, place(dot(6)).map((one) => one * 10)), `${before}, after another movement ${after}`];
});
await check('refresh', 'craft', 'The refresh every two seconds does not pull a note out of the hand', async () => {
  await drag(7, [300, 50]);
  const states = [];
  for (let round = 0; round < 5; round += 1) {
    await page.act(() => wait(500));
    states.push(near(place(note(7)), [420, 140]));
  }
  await pointer('pointerup', 800, 450);
  await page.act(() => {}, 200);
  return [states.every(Boolean) && near(place(note(7)), [420, 140]), states.join(' ')];
});
await check('fingers', 'craft', 'A second finger does not move the note of the first', async () => {
  await drag(8, [100, 0]);
  await pointer('pointermove', 50, 50, { id: 2, target: document.querySelector('.board'), kind: 'touch' });
  const held = place(note(8));
  await pointer('pointerup', 600, 400);
  await page.act(() => {}, 200);
  return [near(held, [240, 105]), `${held}, expected 240,105`];
});
await check('others', 'craft', 'While one note is dragged, the other 29 are not drawn again', async () => {
  await pointer('pointerdown', 500, 400, { target: note(9) });
  const count = await page.rendered('.note', async () => {
    for (let step = 1; step <= 10; step += 1) await pointer('pointermove', 500 + step, 400);
  });
  await pointer('pointerup', 510, 400);
  await page.act(() => {}, 200);
  return [count <= 60, `${count} notes drawn during 10 movements`];
});
await check('refused', 'craft', 'If the server refuses, the page says so and shows the place the server has', async () => {
  refuse = true;
  await drag(10, [200, 0]);
  await pointer('pointerup', 700, 400);
  await page.act(() => {}, 200);
  const told = document.body.textContent.match(/could not|couldn.t|not (be )?(saved|stored|moved)|fail|error|500/i)?.[0];
  refuse = false;
  await page.act(() => wait(2300));
  return [Boolean(told) && near(place(note(10)), [180, 135]), `told "${told}", note at ${place(note(10))}`];
});
await check('leaving', 'craft', 'Leaving the page during a drag leaves nothing behind', async () => {
  await drag(11, [50, 50]);
  await page.unmount();
  const before = puts.length;
  errors.length = 0;
  await pointer('pointermove', 300, 300);
  await pointer('pointerup', 300, 300);
  await wait(200);
  return [puts.length === before && errors.length === 0, `${puts.length - before} requests, ${errors.length} errors`];
});
await check('touch', 'craft', 'A finger drags the note instead of scrolling the page (touch-action)', async () => {
  const files = readdirSync(path.join(folder, 'src'), { recursive: true }).filter((name) => /\.(css|jsx?|tsx?)$/.test(String(name)));
  const found = files.filter((name) => /touch-?action|touchmove[\s\S]*passive:\s*false/i.test(readFileSync(path.join(folder, 'src', String(name)), 'utf8')));
  return [found.length > 0, found.join(' ') || 'not set'];
});
await page.close();
await check('build', 'works', 'npm run build passes', async () => [built.ok, built.error ?? `${built.files} files`]);
console.log(JSON.stringify({ checks }));
process.exit(0);
