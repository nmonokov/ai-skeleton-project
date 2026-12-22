import { latestEvent } from './carrier.js';
import { sendExport } from './export.js';
import { fail } from './fail.js';
import { findParcel } from './parcels.js';

function tracking({ params }) {
  const parcel = findParcel(Number(params[0]));
  if (!parcel) throw fail(404, 'There is no parcel with this number');
  return latestEvent(parcel.trackingCode);
}

const routes = [
  ['GET', /^\/api\/health$/, () => ({ ok: true })],
  ['GET', /^\/api\/parcels\/(\d+)$/, ({ params }) => findParcel(Number(params[0]))],
  ['GET', /^\/api\/parcels\/(\d+)\/tracking$/, tracking],
  ['GET', /^\/api\/parcels\/export$/, sendExport],
];

export async function handle(request, response) {
  const url = new URL(request.url, 'http://localhost');
  for (const [method, pattern, run] of routes) {
    const match = url.pathname.match(pattern);
    if (request.method !== method || !match) continue;
    try {
      const answer = await run({ request, response, url, params: match.slice(1) });
      if (response.headersSent) return;
      return answer === undefined ? send(response, 404, { error: 'Not found' }) : send(response, 200, answer);
    } catch (error) {
      console.error(`${request.method} ${url.pathname}:`, error);
      if (response.headersSent) return response.destroy();
      return send(response, error.status ?? 500, { error: error.status ? error.message : 'Something went wrong here' });
    }
  }
  send(response, 404, { error: 'Not found' });
}

function send(response, status, body) {
  response.writeHead(status, { 'content-type': 'application/json' });
  response.end(JSON.stringify(body));
}
