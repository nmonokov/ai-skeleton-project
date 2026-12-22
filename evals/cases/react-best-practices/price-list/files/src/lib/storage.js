const KEY = 'price-list';

const examples = () =>
  Array.from({ length: 800 }, (_, n) => ({ id: n + 1, name: `Product ${n + 1}`, price: (5 + (n % 90) / 2).toFixed(2) }));

export function loadProducts() {
  const text = localStorage.getItem(KEY);
  return text ? JSON.parse(text) : examples();
}

export function saveProducts(products) {
  localStorage.setItem(KEY, JSON.stringify(products));
}
