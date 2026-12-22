import { findOrder, placeOrder } from './orders.js';
import { monthReport } from './reports.js';

const routes = [
  ['GET', /^\/api\/health$/, () => ({ ok: true })],
  ['POST', /^\/api\/orders$/, async ({ request }) => placeOrder(await readJson(request))],
  ['GET', /^\/api\/orders\/([\w-]+)$/, ({ params }) => findOrder(params[0])],
  ['GET', /^\/api\/reports\/(\d{4}-\d{2})$/, ({ params }) => monthReport(params[0])],
];

export async function handle(request, response) {
  const { pathname } = new URL(request.url, 'http://localhost');
  for (const [method, pattern, run] of routes) {
    const match = pathname.match(pattern);
    if (request.method !== method || !match) continue;
    try {
      const answer = await run({ request, params: match.slice(1) });
      return answer === undefined ? send(response, 404, { error: 'Not found' }) : send(response, 200, answer);
    } catch (error) {
      if (!error.status) console.error(`${request.method} ${pathname}:`, error);
      return send(response, error.status ?? 500, { error: error.status ? error.message : 'Something went wrong here' });
    }
  }
  send(response, 404, { error: 'Not found' });
}

async function readJson(request) {
  let text = '';
  for await (const chunk of request) text += chunk;
  return JSON.parse(text);
}

function send(response, status, body) {
  response.writeHead(status, { 'content-type': 'application/json' });
  response.end(JSON.stringify(body));
}
