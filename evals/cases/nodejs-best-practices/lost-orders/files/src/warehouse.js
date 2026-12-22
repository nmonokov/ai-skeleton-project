export async function sendToWarehouse(order) {
  await fetch(`${process.env.WAREHOUSE_URL}/orders`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ reference: order.id, sku: order.sku, quantity: order.quantity }),
  }).catch(() => {});
}
