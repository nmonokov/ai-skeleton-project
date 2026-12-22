import { useContext } from 'react';
import { ListContext } from './ListContext.js';
import ProductRow from './ProductRow.jsx';

export default function ProductTable() {
  const { products, width, setWidth } = useContext(ListContext);

  function startResize(event) {
    const from = event.clientX;
    const move = (next) => setWidth(Math.max(120, width + next.clientX - from));
    const stop = () => {
      window.removeEventListener('mousemove', move);
      window.removeEventListener('mouseup', stop);
    };
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', stop);
  }

  return (
    <table>
      <thead>
        <tr>
          <th style={{ width }}>
            Product <span className="divider" onMouseDown={startResize} />
          </th>
          <th>Price</th>
          <th>With tax</th>
        </tr>
      </thead>
      <tbody>
        {products.map((product, index) => (
          <ProductRow key={product.id} index={index} />
        ))}
      </tbody>
    </table>
  );
}
