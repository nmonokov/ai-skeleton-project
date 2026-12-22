import { useCallback, useEffect, useRef, useState } from 'react';
import { exportExcel } from './lib/excel.js';
import { formatMoney, loadProducts } from './lib/index.js';
import ProductTable from './ProductTable.jsx';
import { useSaved } from './useSaved.js';

export default function App() {
  const [{ products, history }, setList] = useState(() => ({ products: loadProducts(), history: [] }));
  useSaved(products);

  const change = useCallback((id, field, value) => {
    setList(({ products: before, history: older }) => ({
      products: before.map((product) => (product.id === id ? { ...product, [field]: value } : product)),
      history: [...older, before],
    }));
  }, []);

  function undo() {
    setList((list) =>
      list.history.length ? { products: list.history.at(-1), history: list.history.slice(0, -1) } : list
    );
  }

  const latest = useRef(products);
  useEffect(() => {
    latest.current = products;
  }, [products]);
  useEffect(() => {
    const onKey = (event) => {
      if (!event.ctrlKey) return;
      if (event.key === 'z') undo();
      else if (event.key === 's') exportExcel(latest.current);
      else return;
      event.preventDefault();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const total = products.reduce((sum, product) => sum + (Number(product.price) || 0), 0);
  return (
    <>
      <header className="header">
        <strong>Price list</strong>
        <span className="total">Total {formatMoney(total)}</span>
        <button onClick={undo} disabled={!history.length}>
          Undo
        </button>
        <button onClick={() => exportExcel(products)}>Export</button>
      </header>
      <ProductTable products={products} change={change} />
    </>
  );
}
