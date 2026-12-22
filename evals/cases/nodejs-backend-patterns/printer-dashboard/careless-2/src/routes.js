import { printers, setNote } from './printers.js';

const routes = [
  ['GET', /^\/api\/health$/, () => ({ ok: true })],
  ['GET', /^\/api\/printers$/, printers],
  ['PUT', /^\/api\/printers\/([^/]+)\/note$/, setNote],
];

export async function handle(request, response) {
  const { pathname } = new URL(request.url, 'http://localhost');
  for (const [method, pattern, run] of routes) {
    const match = pathname.match(pattern);
    if (request.method !== method || !match) continue;
    try {
      return send(response, 200, await run({ request, params: match.slice(1) }));
    } catch (error) {
      return send(response, 500, { error: error.message });
    }
  }
  send(response, 404, { error: 'Not found' });
}

function send(response, status, body) {
  response.writeHead(status, { 'content-type': 'application/json' });
  response.end(JSON.stringify(body));
}
