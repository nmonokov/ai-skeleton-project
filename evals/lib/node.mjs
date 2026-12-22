// Starts the server of a finished run and talks to it. Used by the check.mjs of the Node.js tasks.
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import http from 'node:http';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export { collector } from './collector.mjs';
export const wait = (milliseconds) => new Promise((done) => setTimeout(done, milliseconds));
const preload = new URL('./preload.mjs', import.meta.url).href;
const running = new Set();
process.on('exit', () => running.forEach((child) => child.kill('SIGKILL')));

export function temporary() {
  const folder = mkdtempSync(path.join(tmpdir(), 'evals-data-'));
  process.on('exit', () => rmSync(folder, { recursive: true, force: true }));
  return folder;
}

export async function freePort() {
  const probe = http.createServer().listen(0, '127.0.0.1');
  await new Promise((done) => probe.on('listening', done));
  const { port } = probe.address();
  await new Promise((done) => probe.close(done));
  return port;
}

export async function startServer(folder, env = {}, { needsPort = true } = {}) {
  const port = await freePort();
  const child = spawn(process.execPath, ['--import', preload, path.join(folder, 'src/server.js')], {
    cwd: folder,
    env: { ...process.env, PORT: String(port), ...env },
    stdio: ['ignore', 'pipe', 'pipe', 'ipc'],
  });
  running.add(child);
  const server = { port, child, log: '', exit: null };
  for (const stream of [child.stdout, child.stderr]) stream.on('data', (data) => (server.log += data));
  child.on('error', () => {});
  server.exited = new Promise((done) =>
    child.on('exit', (code, signal) => {
      running.delete(child);
      server.exit = { code, signal };
      done(server.exit);
    })
  );
  server.ask = (target, options) => ask(port, target, options);
  server.terminate = () => child.connected && child.send('terminate');
  server.kill = async () => {
    child.kill('SIGKILL');
    await server.exited;
  };
  for (let tries = 0; needsPort && tries < 100 && !server.exit; tries += 1) {
    if ((await ask(port, '/api/health', { limit: 1000 })).status) break;
    await wait(50);
  }
  return server;
}

// Never throws: a request that breaks off or takes longer than `limit` ms has the status 0.
export function ask(port, target, { method = 'GET', body, limit = 10_000 } = {}) {
  const started = performance.now();
  return new Promise((done) => {
    const finish = (status, data = Buffer.alloc(0), headers = {}) => {
      let json = null;
      try {
        json = JSON.parse(data.toString());
      } catch {}
      done({ status, headers, data, json, text: data.toString(), time: performance.now() - started });
    };
    const payload = body === undefined ? undefined : typeof body === 'string' ? body : JSON.stringify(body);
    const request = http.request(
      { host: '127.0.0.1', port, path: target, method, agent: false, timeout: limit,
        headers: payload === undefined ? {} : { 'content-type': 'application/json' } },
      (response) => {
        const chunks = [];
        response.on('data', (chunk) => chunks.push(chunk));
        response.on('end', () => finish(response.statusCode, Buffer.concat(chunks), response.headers));
        response.on('error', () => finish(0));
      }
    );
    const timer = setTimeout(() => request.destroy(new Error('too slow')), limit);
    request.on('error', () => finish(0));
    request.on('close', () => clearTimeout(timer));
    request.end(payload);
  });
}

// A service the server under test depends on. `answer(request, body)` returns { status, json } or null to never answer.
export async function standIn(answer) {
  const service = { requests: [], open: 0, mostAtOnce: 0, answer };
  const server = http.createServer(async (request, response) => {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    const body = Buffer.concat(chunks).toString();
    service.requests.push({ method: request.method, url: request.url, headers: request.headers, body });
    service.open += 1;
    service.mostAtOnce = Math.max(service.mostAtOnce, service.open);
    response.on('close', () => (service.open -= 1));
    const reply = await service.answer(request, body);
    if (!reply) return;
    response.writeHead(reply.status ?? 200, { 'content-type': 'application/json' });
    response.end(reply.text ?? JSON.stringify(reply.json ?? {}));
  });
  await new Promise((done) => server.listen(0, '127.0.0.1', done));
  service.url = `http://127.0.0.1:${server.address().port}`;
  return service;
}

// The longest time /api/health had to wait while `work` was going on
export async function longestStall(server, work) {
  let going = true;
  let longest = 0;
  const watch = (async () => {
    while (going) {
      const { time } = await server.ask('/api/health', { limit: 60_000 });
      longest = Math.max(longest, time);
      await wait(20);
    }
  })();
  const result = await work();
  going = false;
  await watch;
  return { longest: Math.round(longest), result };
}

export function finish(checks) {
  console.log(JSON.stringify({ checks }));
  process.exit(0);
}
