// Every request goes through here, so that a failure always names its path.
async function get(path) {
  const response = await fetch(`/api${path}`);
  if (!response.ok) throw new Error(`${path} answered ${response.status}`);
  return response.json();
}

export const getShop = () => get('/shop');
export const getOrders = () => get('/orders');
export const getCustomers = () => get('/customers');
export const getMechanics = () => get('/mechanics');
