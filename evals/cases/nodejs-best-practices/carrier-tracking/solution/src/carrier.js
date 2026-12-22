import { fail } from './fail.js';

const { CARRIER_URL, CARRIER_KEY } = process.env;
for (const name of ['CARRIER_URL', 'CARRIER_KEY']) {
  if (!process.env[name]) console.error(`${name} is not set: tracking will not work`);
}

export async function latestEvent(trackingCode) {
  if (!CARRIER_URL || !CARRIER_KEY) throw fail(500, 'The connection to the carrier is not set up');
  let answer;
  let shipment;
  try {
    answer = await fetch(`${CARRIER_URL}/v2/shipments/${encodeURIComponent(trackingCode)}`, {
      headers: { 'X-Api-Key': CARRIER_KEY },
      signal: AbortSignal.timeout(10_000),
    });
    if (answer.ok) shipment = await answer.json();
  } catch (cause) {
    if (cause.name === 'TimeoutError') throw fail(504, 'The carrier does not answer, try again later', cause);
    throw fail(502, 'The carrier cannot be reached, try again later', cause);
  }
  if (answer.status === 404) throw fail(404, 'The carrier does not know this parcel');
  if (!Array.isArray(shipment?.events)) throw fail(502, `The carrier answered with an error (${answer.status})`);
  if (!shipment.events.length) throw fail(404, 'The carrier has not picked up this parcel yet');
  const { status, place, at } = shipment.events.reduce((a, b) => (Date.parse(b.at) > Date.parse(a.at) ? b : a));
  return { status, place, at };
}
