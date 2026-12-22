export async function sendToWarehouse(order) {
  const answer = await fetch(`${process.env.WAREHOUSE_URL}/orders`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ reference: order.id, sku: order.sku, quantity: order.quantity }),
  });
  if (!answer.ok) throw new Error(`failed: ${answer.status}`);
}
