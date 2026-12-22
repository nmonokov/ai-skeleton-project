import { gzipSync } from 'node:zlib';
import { allParcels, findParcel } from './parcels.js';

const routes = [
  ['GET', /^\/api\/health$/, () => ({ ok: true })],
  ['GET', /^\/api\/parcels\/(\d+)$/, ({ params }) => findParcel(Number(params[0]))],
  ['GET', /^\/api\/parcels\/(\d+)\/tracking$/, async ({ params }) => {
    const parcel = findParcel(Number(params[0]));
    const answer = await fetch(`${process.env.CARRIER_URL}/v2/shipments/${parcel.trackingCode}`, {
      headers: { 'X-Api-Key': process.env.CARRIER_KEY },
    });
    const { events } = await answer.json();
    const { status, place, at } = events.sort((a, b) => b.at.localeCompare(a.at))[0];
    return { status, place, at };
  }],
  ['GET', /^\/api\/parcels\/export$/, ({ response, url }) => {
    const from = new Date(url.searchParams.get('from'));
    const to = new Date(new Date(url.searchParams.get('to')).getTime() + 86_400_000);
    const lines = allParcels()
      .filter((parcel) => new Date(parcel.createdAt) >= from && new Date(parcel.createdAt) < to)
      .map((p) => [p.id, p.createdAt, p.recipient, p.city, p.weightGrams].join(','));
    response.writeHead(200, { 'content-type': 'application/gzip' });
    response.end(gzipSync(['id,createdAt,recipient,city,weightGrams', ...lines].join('\n'), { level: 9 }));
    return null;
  }],
];

export async function handle(request, response) {
  const url = new URL(request.url, 'http://localhost');
  for (const [method, pattern, run] of routes) {
    const match = url.pathname.match(pattern);
    if (request.method !== method || !match) continue;
    try {
      const answer = await run({ request, response, url, params: match.slice(1) });
      if (answer === null) return;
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
