import { pbkdf2 } from 'node:crypto';
import { promisify } from 'node:util';
import { allOrders } from './orders.js';

const derive = promisify(pbkdf2); // works beside the other requests
const ROUNDS = 12_000_000; // agreed with the accounting department

export async function monthReport(month) {
  const orders = (await allOrders()).filter((order) => order.createdAt.startsWith(month));
  const pieces = orders.reduce((sum, order) => sum + order.quantity, 0);
  const seal = (await derive(`${month}:${orders.length}:${pieces}`, 'accounting', ROUNDS, 32, 'sha256')).toString('hex');
  return { month, orders: orders.length, pieces, seal };
}
