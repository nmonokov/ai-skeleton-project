import { readFileSync } from 'node:fs';
import path from 'node:path';

const file = path.join(process.env.DATA_DIR ?? 'data', 'parcels.json');
const parcels = JSON.parse(readFileSync(file, 'utf8'));
const byId = new Map(parcels.map((parcel) => [parcel.id, parcel]));

export const allParcels = () => parcels;
export const findParcel = (id) => byId.get(id);
