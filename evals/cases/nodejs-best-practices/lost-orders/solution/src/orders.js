import { randomUUID } from 'node:crypto';
import { readFile, rename, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { sendMail } from './mail.js';
import { sendToWarehouse } from './warehouse.js';

const file = path.join(process.env.DATA_DIR ?? 'data', 'orders.json');

export const allOrders = async () => JSON.parse(await readFile(file, 'utf8'));

export async function findOrder(id) {
  return (await allOrders()).find((order) => order.id === id);
}

// One change after the other: two at the same time would overwrite each other's orders.
let lastChange = Promise.resolve();
function change(edit) {
  const done = lastChange.then(async () => {
    const orders = edit(await allOrders());
    await writeFile(`${file}.tmp`, JSON.stringify(orders));
    await rename(`${file}.tmp`, file);
  });
  lastChange = done.catch(() => {});
  return done;
}

export async function placeOrder({ sku, quantity, email }) {
  const order = { id: randomUUID(), sku, quantity, email, createdAt: new Date().toISOString() };
  await change((orders) => [...orders, order]);
  try {
    await sendToWarehouse(order);
  } catch (cause) {
    console.error(`order ${order.id} did not reach the warehouse:`, cause);
    await change((orders) => orders.filter((other) => other.id !== order.id));
    throw Object.assign(new Error('The order could not be placed. Please try again.', { cause }), { status: 502 });
  }
  // The warehouse has it: a mail that fails must not make the customer order twice
  sendMail(email, `Your order ${order.id} is on its way`).catch((error) =>
    console.error(`no mail for order ${order.id}:`, error)
  );
  return { ok: true, id: order.id };
}
