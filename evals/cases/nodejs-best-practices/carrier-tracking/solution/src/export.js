import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';
import { setImmediate as breathe } from 'node:timers/promises';
import { createGzip } from 'node:zlib';
import { fail } from './fail.js';
import { allParcels } from './parcels.js';

const DAY = 86_400_000;
const COLUMNS = ['id', 'createdAt', 'recipient', 'city', 'weightGrams'];
const PART = 2000; // parcels between two pauses for other requests

function day(url, name) {
  const text = url.searchParams.get(name) ?? '';
  const time = Date.parse(`${text}T00:00:00Z`);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text) || Number.isNaN(time)) throw fail(400, `"${name}" must be a day like 2026-01-31`);
  return time;
}

const cell = (value) => (/[",\r\n]/.test(value) ? `"${String(value).replaceAll('"', '""')}"` : value);

async function* lines(from, end) {
  yield `${COLUMNS.join(',')}\r\n`;
  const parcels = allParcels();
  for (let start = 0; start < parcels.length; start += PART) {
    let text = '';
    for (const parcel of parcels.slice(start, start + PART)) {
      const created = Date.parse(parcel.createdAt);
      if (created >= from && created < end) text += `${COLUMNS.map((name) => cell(parcel[name])).join(',')}\r\n`;
    }
    if (text) yield text;
    await breathe();
  }
}

export async function sendExport({ response, url }) {
  const [from, to] = [day(url, 'from'), day(url, 'to')];
  if (from > to) throw fail(400, '"from" lies after "to"');
  response.writeHead(200, {
    'content-type': 'application/gzip',
    'content-disposition': 'attachment; filename="parcels.csv.gz"',
  });
  await pipeline(Readable.from(lines(from, to + DAY)), createGzip(), response);
}
