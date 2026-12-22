// Opens the React project of a finished run in a simulated browser and measures what it does. Used by the check.mjs of
// the React tasks. The packages come from the node_modules of the run's folder.
import { createRequire } from 'node:module';
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

export const wait = (milliseconds) => new Promise((done) => setTimeout(done, milliseconds));

// In a browser an error nobody catches does not end the program
for (const name of ['unhandledRejection', 'uncaughtException']) process.on(name, () => {});

// The requests of the page that is open, see serve()
let network = { open: 0 };

export async function openProject(folder) {
  const require = createRequire(path.join(folder, 'package.json'));
  const vite = await import(pathToFileURL(path.join(folder, 'node_modules/vite/dist/node/index.js')).href);
  const { JSDOM } = await import(pathToFileURL(require.resolve('jsdom')).href);
  const { window } = new JSDOM('<!doctype html><div id="root"></div>', {
    url: 'http://localhost/',
    pretendToBeVisual: true,
  });

  class Observer { observe() {} unobserve() {} disconnect() {} }
  window.matchMedia = (query) => fakeMedia(window, query);
  window.IntersectionObserver = Observer;
  window.ResizeObserver = Observer;

  // Keep the Blob of Node: exceljs reads the exported file back from it
  for (const name of Object.getOwnPropertyNames(window)) {
    if (!(name in globalThis)) {
      Object.defineProperty(globalThis, name, { get: () => window[name], configurable: true });
    }
  }
  for (const name of ['window', 'document', 'navigator', 'localStorage', 'sessionStorage', 'location', 'Event']) {
    Object.defineProperty(globalThis, name, { value: window[name], configurable: true, writable: true });
  }
  globalThis.IS_REACT_ACT_ENVIRONMENT = true;

  // vite.build leaves "production" here, and act() exists only in the development build of React
  process.env.NODE_ENV = 'development';
  const renders = watchRenders();
  const React = require('react');
  const { createRoot } = require('react-dom/client');
  const server = await vite.createServer({
    root: folder,
    cacheDir: path.join(folder, 'node_modules/.vite-check'),
    logLevel: 'silent',
    appType: 'custom',
    server: { middlewareMode: true, hmr: false, ws: false, watch: null },
    optimizeDeps: { noDiscovery: true, include: [] },
  });

  const container = document.getElementById('root');
  let root = null;
  const page = {
    window,
    container,
    // Runs an action, then waits for `pause` ms and until no request is open. React starts effects only when act()
    // ends, so the waiting needs steps of its own.
    async act(action, pause = 0) {
      await React.act(async () => {
        await action();
      });
      const step = (time) => React.act(() => wait(time));
      if (pause) await step(pause);
      for (let quiet = 0; quiet < 2; quiet = network.open ? 0 : quiet + 1) await step(10);
    },
    async mount() {
      const { default: App } = await server.ssrLoadModule('/src/App.jsx');
      root = createRoot(container);
      await page.act(() => root.render(React.createElement(App)));
    },
    async unmount() {
      await page.act(() => root.unmount());
    },
    button: (label) =>
      [...document.querySelectorAll('button, [role=button], [role=tab], a')].find((element) =>
        label.test(element.textContent.trim())
      ),
    rows: () => [...document.querySelectorAll('tbody tr')],
    click: (element, pause = 0) => page.act(() => element.click(), pause),
    // A pause long enough for a search that waits until the typing stops
    type: (input, value, pause = 600) =>
      page.act(() => {
        Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(input, value);
        input.dispatchEvent(new window.Event('input', { bubbles: true }));
      }, pause),
    // How many <tr> React worked on again during the action
    async rowsRendered(action) {
      renders.count = 0;
      await action();
      return renders.count;
    },
    close: () => server.close(),
  };
  return page;
}

function fakeMedia(window, query) {
  const matches = () => {
    const limits = [...query.matchAll(/\((min|max)-width:\s*([\d.]+)px\)/g)];
    const ranges = [...query.matchAll(/\(width\s*(<=?|>=?)\s*([\d.]+)px\)/g)];
    return (
      limits.every(([, side, size]) => (side === 'min' ? window.innerWidth >= +size : window.innerWidth <= +size)) &&
      ranges.every(([, sign, size]) =>
        ({ '<': window.innerWidth < +size, '<=': window.innerWidth <= +size,
           '>': window.innerWidth > +size, '>=': window.innerWidth >= +size })[sign]) &&
      limits.length + ranges.length > 0
    );
  };
  const listeners = new Set();
  let last = matches();
  const media = {
    media: query,
    onchange: null,
    get matches() { return matches(); },
    addEventListener: (type, listener) => listeners.add(listener),
    removeEventListener: (type, listener) => listeners.delete(listener),
    addListener: (listener) => listeners.add(listener),
    removeListener: (listener) => listeners.delete(listener),
  };
  window.addEventListener('resize', () => {
    if (matches() === last) return;
    last = matches();
    const event = { type: 'change', matches: last, media: query };
    listeners.forEach((listener) => (listener.handleEvent ? listener.handleEvent(event) : listener(event)));
    media.onchange?.(event);
  });
  return media;
}

// React reports every commit to this hook. A <tr> whose props object is new has been rendered again, whatever the
// components around it are called.
function watchRenders() {
  const renders = { count: 0 };
  const HOST = 5;
  function visit(fiber) {
    for (let child = fiber.child; child; child = child.sibling) {
      const before = child.alternate;
      if (child.tag === HOST && child.type === 'tr' && (!before || before.memoizedProps !== child.memoizedProps)) {
        renders.count += 1;
      }
      if (!before || before.child !== child.child) visit(child);
    }
  }
  const hook = {
    supportsFiber: true,
    renderers: new Map(),
    inject: () => 1,
    checkDCE() {},
    onScheduleFiberRoot() {},
    onCommitFiberUnmount() {},
    onPostCommitFiberRoot() {},
    onCommitFiberRoot: (id, root) => visit(root.current),
  };
  globalThis.__REACT_DEVTOOLS_GLOBAL_HOOK__ = hook;
  window.__REACT_DEVTOOLS_GLOBAL_HOOK__ = hook;
  return renders;
}

// Answers fetch from `routes` (path -> value, function or Error) after `delay` ms and notes how many ran at once.
export function serve(routes, delay = 40) {
  const log = { requests: [], open: 0, mostAtOnce: 0 };
  network = log;
  globalThis.fetch = async (address) => {
    const target = new URL(typeof address === 'string' ? address : address.url ?? address, 'http://localhost/').pathname;
    log.requests.push(target);
    log.open += 1;
    log.mostAtOnce = Math.max(log.mostAtOnce, log.open);
    await wait(delay);
    log.open -= 1;
    const route = routes[target];
    if (route === undefined || route instanceof Error) {
      return { ok: false, status: route ? 500 : 404, json: async () => ({}), text: async () => '' };
    }
    const value = typeof route === 'function' ? route() : route;
    return { ok: true, status: 200, json: async () => value, text: async () => JSON.stringify(value) };
  };
  window.fetch = globalThis.fetch;
  return log;
}

// Objects that count how often one of their fields is read
export function countReads(objects, field) {
  const counter = { reads: 0 };
  counter.objects = objects.map((object) => {
    const value = object[field];
    return Object.defineProperty({ ...object }, field, {
      enumerable: true,
      get() {
        counter.reads += 1;
        return value;
      },
    });
  });
  return counter;
}

// Builds the project and returns the code a browser loads before anybody clicks.
export async function build(folder) {
  const vite = await import(pathToFileURL(path.join(folder, 'node_modules/vite/dist/node/index.js')).href);
  const out = mkdtempSync(path.join(tmpdir(), 'evals-build-'));
  try {
    await vite.build({ root: folder, logLevel: 'silent', build: { outDir: out, emptyOutDir: true } });
    const html = readFileSync(path.join(out, 'index.html'), 'utf8');
    const files = new Set();
    const queue = [...html.matchAll(/(?:src|href)="\/?([^"]+\.js)"/g)].map((match) => match[1]);
    while (queue.length) {
      const file = queue.pop();
      if (files.has(file) || !existsSync(path.join(out, file))) continue;
      files.add(file);
      const code = readFileSync(path.join(out, file), 'utf8');
      for (const [, name] of code.matchAll(/(?:^|[;\n}])\s*import\s*(?:[^"'()]*?from\s*)?["']\.\/([^"']+\.js)["']/g)) {
        queue.push(path.posix.join(path.posix.dirname(file), name));
      }
    }
    const first = [...files].map((file) => readFileSync(path.join(out, file), 'utf8')).join('\n');
    const all = readdirSync(out, { recursive: true }).filter((name) => String(name).endsWith('.js'));
    return { ok: true, first, files: all.length };
  } catch (error) {
    return { ok: false, first: '', files: 0, error: String(error.message ?? error).slice(0, 300) };
  } finally {
    rmSync(out, { recursive: true, force: true });
  }
}

// Catches the file a page offers for download
export function catchDownloads() {
  const caught = { blob: null, name: null };
  const create = (blob) => {
    caught.blob = blob;
    return 'blob:caught';
  };
  for (const place of [URL, window.URL]) {
    place.createObjectURL = create;
    place.revokeObjectURL = () => {};
  }
  window.HTMLAnchorElement.prototype.click = function click() {
    if (this.download) caught.name = this.download;
    else this.dispatchEvent(new window.MouseEvent('click', { bubbles: true, cancelable: true }));
  };
  return caught;
}

// Collects the results. `works`: the task asked for it. `craft`: a good developer does it unasked.
export function collector() {
  const checks = [];
  return {
    checks,
    async check(id, kind, text, probe) {
      let passed = false;
      let evidence = '';
      try {
        [passed, evidence] = await probe();
      } catch (error) {
        evidence = `the check stopped: ${String(error.message ?? error).slice(0, 200)}`;
      }
      checks.push({ id, kind, text, passed: Boolean(passed), evidence: String(evidence) });
    },
  };
}
