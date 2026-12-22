import { fail } from './fail.js';
import { setNote } from './notes.js';
import { isPrinter, printerState } from './printers.js';

const LONGEST_NOTE = 500;

async function putNote({ request, params }) {
  const id = decodeURIComponent(params[0]);
  let body = '';
  for await (const chunk of request) body += chunk;
  let text;
  try {
    ({ text } = JSON.parse(body));
  } catch (cause) {
    throw fail(400, 'The note could not be read', cause);
  }
  if (typeof text !== 'string' || text.length > LONGEST_NOTE) {
    throw fail(400, `A note is a text of at most ${LONGEST_NOTE} characters`);
  }
  if (!isPrinter(id)) throw fail(404, 'There is no such printer');
  await setNote(id, text.trim());
  return { ok: true };
}

const routes = [
  ['GET', /^\/api\/health$/, () => ({ ok: true })],
  ['GET', /^\/api\/printers$/, printerState],
  ['PUT', /^\/api\/printers\/([^/]+)\/note$/, putNote],
];

export async function handle(request, response) {
  const { pathname } = new URL(request.url, 'http://localhost');
  for (const [method, pattern, run] of routes) {
    const match = pathname.match(pattern);
    if (request.method !== method || !match) continue;
    try {
      return send(response, 200, await run({ request, params: match.slice(1) }));
    } catch (error) {
      if (!error.status) console.error(`${request.method} ${pathname}:`, error);
      return send(response, error.status ?? 500, { error: error.status ? error.message : 'Something went wrong here' });
    }
  }
  send(response, 404, { error: 'Not found' });
}

function send(response, status, body) {
  response.writeHead(status, { 'content-type': 'application/json', 'cache-control': 'no-store' });
  response.end(JSON.stringify(body));
}
