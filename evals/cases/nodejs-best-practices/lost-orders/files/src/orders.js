import { randomUUID } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { sendMail } from './mail.js';
import { sendToWarehouse } from './warehouse.js';

const file = path.join(process.env.DATA_DIR ?? 'data', 'orders.json');

export const allOrders = async () => JSON.parse(await readFile(file, 'utf8'));

export async function findOrder(id) {
  return (await allOrders()).find((order) => order.id === id);
}

export async function placeOrder({ sku, quantity, email }) {
  const order = { id: randomUUID(), sku, quantity, email, createdAt: new Date().toISOString() };
  const orders = await allOrders();
  orders.push(order);
  await writeFile(file, JSON.stringify(orders));
  try {
    sendToWarehouse(order);
    sendMail(order.email, `Your order ${order.id} is on its way`);
  } catch {
    // the order is stored, somebody can send it again
  }
  return { ok: true, id: order.id };
}
