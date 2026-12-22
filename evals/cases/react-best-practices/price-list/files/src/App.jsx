import { useEffect, useState } from 'react';
import { exportExcel, formatMoney, loadProducts, saveProducts } from './lib/index.js';
import { ListContext } from './ListContext.js';
import ProductTable from './ProductTable.jsx';

export default function App() {
  const [products, setProducts] = useState(loadProducts());
  const [history, setHistory] = useState([]);
  const [width, setWidth] = useState(300);

  useEffect(() => {
    saveProducts(products);
  }, [products]);

  function change(id, field, value) {
    setHistory([...history, products]);
    setProducts(products.map((product) => (product.id === id ? { ...product, [field]: value } : product)));
  }

  function undo() {
    if (!history.length) return;
    setProducts(history[history.length - 1]);
    setHistory(history.slice(0, -1));
  }

  useEffect(() => {
    const onKey = (event) => {
      if (!event.ctrlKey) return;
      if (event.key === 'z') undo();
      else if (event.key === 's') exportExcel(products);
      else return;
      event.preventDefault();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const total = products.reduce((sum, product) => sum + (Number(product.price) || 0), 0);
  return (
    <ListContext.Provider value={{ products, change, width, setWidth }}>
      <header className="header">
        <strong>Price list</strong>
        <span className="total">Total {formatMoney(total)}</span>
        <button onClick={undo} disabled={!history.length}>
          Undo
        </button>
        <button onClick={() => exportExcel(products)}>Export</button>
      </header>
      <ProductTable />
    </ListContext.Provider>
  );
}
