import { backupState, startBackup } from './backups.js';

const routes = [
  ['GET', /^\/api\/health$/, () => ({ ok: true })],
  ['GET', /^\/api\/backups$/, backupState],
  ['POST', /^\/api\/backups$/, startBackup, 202],
];

export async function handle(request, response) {
  const { pathname } = new URL(request.url, 'http://localhost');
  for (const [method, pattern, run, status = 200] of routes) {
    const match = pathname.match(pattern);
    if (request.method !== method || !match) continue;
    try {
      return send(response, status, await run({ request, params: match.slice(1) }));
    } catch (error) {
      return send(response, error.status ?? 500, { error: error.message });
    }
  }
  send(response, 404, { error: 'Not found' });
}

function send(response, status, body) {
  response.writeHead(status, { 'content-type': 'application/json' });
  response.end(JSON.stringify(body));
}
