const LIMIT = 5_000;

// Sends JSON to another service. Throws if it does not take it in time.
export async function post(url, body) {
  const answer = await fetch(url, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(LIMIT),
  });
  if (!answer.ok) throw new Error(`${url} answered ${answer.status}`);
}
