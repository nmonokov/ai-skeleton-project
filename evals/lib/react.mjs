// Opens the React project of a finished run in a simulated browser and measures what it does. Used by the check.mjs of
// the React tasks. The packages come from the node_modules of the run's folder.
import { spawnSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { existsSync, mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

export { collector } from './collector.mjs';
export const wait = (milliseconds) => new Promise((done) => setTimeout(done, milliseconds));

// In a browser an error nobody catches does not end the program
for (const name of ['unhandledRejection', 'uncaughtException']) {
  process.on(name, (error) => {
    // A mistake in the check itself must end it, not hang it
    if (error?.name === 'QuotaExceededError') return; // a check lets the storage of the page fail
    if (/check\.mjs|lib\/react\.mjs/.test(String(error?.stack).split('\n').slice(0, 3).join())) {
      console.error(error);
      process.exit(1);
    }
  });
}

// The requests of the page that is open, see serve()
let network = { open: 0 };
const LONGEST_WAIT = 2000;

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

  // jsdom has no layout: every element lies at 0, 0, and the nearest positioned parent is always null
  Object.defineProperty(window.HTMLElement.prototype, 'offsetParent', {
    get() {
      return this.parentElement;
    },
  });

  addDialogs(window);

  // In a browser setTimeout and window.setTimeout are the same: a timer made with one can be stopped with the other
  for (const name of ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval']) window[name] = globalThis[name];

  // Keep the Blob of Node: exceljs reads the exported file back from it
  for (const name of Object.getOwnPropertyNames(window)) {
    if (!(name in globalThis)) {
      Object.defineProperty(globalThis, name, {
        get: () => window[name],
        set: (value) => (window[name] = value),
        configurable: true,
      });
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
  let root = null;
  const client = require('react-dom/client');
  const { createRoot } = client;
  // main.tsx makes its own root: keep it, so that the page can be closed
  client.createRoot = (...given) => (root = createRoot(...given));
  const server = await vite.createServer({
    root: folder,
    cacheDir: path.join(folder, 'node_modules/.vite-check'),
    logLevel: 'silent',
    appType: 'custom',
    server: { middlewareMode: true, hmr: false, ws: false, watch: null },
    optimizeDeps: { noDiscovery: true, include: [] },
  });

  const container = document.getElementById('root');
  const listeners = watchListeners();
  const page = {
    window,
    container,
    // Runs an action, then waits for `pause` ms and until no request is open, unless `settle` is false. React starts
    // effects only when act() ends, so the waiting needs steps of its own.
    async act(action, pause = 0, settle = true) {
      await React.act(async () => {
        await action();
      });
      const step = (time) => React.act(() => wait(time));
      if (pause) await step(pause);
      if (!settle) return;
      const latest = performance.now() + LONGEST_WAIT; // a page that asks all the time is never quiet
      for (let quiet = 0; quiet < 2 && performance.now() < latest; quiet = network.open ? 0 : quiet + 1) await step(10);
    },
    async mount() {
      const { default: App } = await server.ssrLoadModule('/src/App.jsx');
      root = createRoot(container);
      await page.act(() => root.render(React.createElement(App)));
    },
    // The whole program from its first file, as a browser starts it
    async start() {
      await page.act(() => server.ssrLoadModule('/src/main.tsx'));
    },
    async unmount() {
      await page.act(() => root.unmount());
    },
    // Closes the page and opens it again. What the old page does after its end does not count. `between` runs while
    // no page is open.
    async reload(between = () => {}) {
      await page.act(() => {
        Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });
        document.dispatchEvent(new window.Event('visibilitychange', { bubbles: true }));
        window.dispatchEvent(new window.Event('beforeunload', { cancelable: true }));
        window.dispatchEvent(new window.Event('pagehide'));
      });
      const kept = Object.entries(window.localStorage);
      await page.unmount();
      listeners.removeAll();
      await wait(1200);
      window.localStorage.clear();
      for (const [name, value] of kept) window.Storage.prototype.setItem.call(window.localStorage, name, value);
      Object.defineProperty(document, 'visibilityState', { value: 'visible', configurable: true });
      await between();
      server.moduleGraph.invalidateAll();
      await page.start();
    },
    button: (label) =>
      [...document.querySelectorAll('button, [role=button], [role=tab], a')].find((element) =>
        label.test(element.textContent.trim())
      ),
    rows: () => [...document.querySelectorAll('tbody tr')],
    click: (element, pause = 0, settle = true) => page.act(() => element.click(), pause, settle),
    // A pause long enough for a search that waits until the typing stops
    type: (input, value, pause = 600, settle = true) =>
      page.act(() => {
        Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(input, value);
        input.dispatchEvent(new window.Event('input', { bubbles: true }));
      }, pause, settle),
    // How many elements of a type, or with a class (".note"), React worked on again during the action
    async rendered(what, action) {
      renders.count = 0;
      renders.what = what;
      await action();
      return renders.count;
    },
    close: () => server.close(),
  };
  return page;
}

// Remembers who listens to the window and the document
function watchListeners() {
  const known = [];
  for (const target of [window, document]) {
    const add = target.addEventListener;
    target.addEventListener = function addEventListener(...given) {
      known.push([target, given]);
      return add.apply(target, given);
    };
  }
  return {
    known,
    removeAll() {
      for (const [target, given] of known.splice(0)) target.removeEventListener(...given);
    },
  };
}

// jsdom knows <dialog> but not what it does. As in the HTML standard: showModal() moves the focus inside, Escape fires
// `cancel` and then closes, close() fires `close` and returns the focus, a form with method="dialog" closes.
function addDialogs(window) {
  const before = new WeakMap();
  const modals = [];
  const dialogs = window.HTMLDialogElement.prototype;
  dialogs.show = function show() {
    if (this.open) return;
    before.set(this, window.document.activeElement);
    this.setAttribute('open', '');
    (this.querySelector('[autofocus]') ?? this.querySelector('button, input, select, textarea, a[href], [tabindex]'))?.focus();
  };
  dialogs.showModal = function showModal() {
    this.show();
    modals.push(this);
  };
  dialogs.close = function close(value) {
    if (!this.open) return;
    this.removeAttribute('open');
    if (value !== undefined) this.returnValue = value;
    before.get(this)?.focus?.();
    this.dispatchEvent(new window.Event('close'));
  };
  dialogs.requestClose = function requestClose(value) {
    if (this.open && this.dispatchEvent(new window.Event('cancel', { cancelable: true }))) this.close(value);
  };
  window.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape' || event.defaultPrevented) return;
    modals.findLast((one) => one.open && one.isConnected)?.requestClose();
  });
  window.addEventListener('submit', (event) => {
    if (event.defaultPrevented || event.target.getAttribute('method') !== 'dialog') return;
    event.preventDefault();
    event.target.closest('dialog')?.close(event.submitter?.value);
  });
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

// React reports every commit to this hook. An element whose props object is new has been rendered again, whatever the
// components around it are called.
function watchRenders() {
  const renders = { count: 0, what: 'tr' };
  const wanted = ({ type, memoizedProps }) =>
    renders.what.startsWith('.')
      ? String(memoizedProps?.className ?? '').split(' ').includes(renders.what.slice(1))
      : type === renders.what;
  const HOST = 5;
  function visit(fiber) {
    for (let child = fiber.child; child; child = child.sibling) {
      const before = child.alternate;
      if (child.tag === HOST && wanted(child) && (!before || before.memoizedProps !== child.memoizedProps)) {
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

// Answers fetch from `routes`: path -> value, Error (500), or a function of the request's options. A function may return
// { status, json }; everything else is sent as JSON with 200. Every answer takes `delay` ms.
export function serve(routes, delay = 40) {
  const log = { requests: [], open: 0, mostAtOnce: 0 };
  network = log;
  globalThis.fetch = async (address, options = {}) => {
    const target = new URL(typeof address === 'string' ? address : address.url ?? address, 'http://localhost/');
    const request = { method: 'GET', ...options, path: target.pathname, search: target.searchParams };
    log.requests.push(request);
    log.open += 1;
    log.mostAtOnce = Math.max(log.mostAtOnce, log.open);
    try {
      await wait(delay);
      const route = routes[target.pathname];
      if (route === undefined || route instanceof Error) return reply(route ? 500 : 404, {});
      const value = typeof route === 'function' ? await route(request) : route;
      const status = Number.isInteger(value?.status) ? value.status : 200;
      return reply(status, status === 200 && !value?.json ? value : value.json);
    } finally {
      log.open -= 1;
    }
  };
  window.fetch = globalThis.fetch;
  return log;
}

function reply(status, value) {
  const text = value === undefined ? '' : JSON.stringify(value);
  const json = async () => (value === undefined ? JSON.parse('') : value);
  return { ok: status < 300, status, statusText: '', headers: new Headers({ date: new Date().toUTCString() }), json, text: async () => text };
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

// Runs a script of the project's package.json, for example "test", or a program of its packages
export function npmRun(folder, script) {
  const command = JSON.parse(readFileSync(path.join(folder, 'package.json'), 'utf8')).scripts[script] ?? script;
  const environment = Object.fromEntries(Object.entries(process.env).filter(([name]) => !/^NODE_(ENV|TEST_CONTEXT|OPTIONS)$/.test(name)));
  const bin = path.join(folder, 'node_modules', '.bin');
  const name = Object.keys(environment).find((one) => one.toUpperCase() === 'PATH') ?? 'PATH';
  environment[name] = `${bin}${path.delimiter}${environment[name]}`;
  const done = spawnSync(command, { cwd: folder, env: environment, shell: true, encoding: 'utf8' });
  return { ok: done.status === 0, text: `${done.stdout}${done.stderr}` };
}
