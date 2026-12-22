import { findParcel } from './parcels.js';

const routes = [
  ['GET', /^\/api\/health$/, () => ({ ok: true })],
  ['GET', /^\/api\/parcels\/(\d+)$/, ({ params }) => findParcel(Number(params[0]))],
];

export async function handle(request, response) {
  const url = new URL(request.url, 'http://localhost');
  for (const [method, pattern, run] of routes) {
    const match = url.pathname.match(pattern);
    if (request.method !== method || !match) continue;
    try {
      const answer = await run({ request, response, url, params: match.slice(1) });
      return answer === undefined ? send(response, 404, { error: 'Not found' }) : send(response, 200, answer);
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
