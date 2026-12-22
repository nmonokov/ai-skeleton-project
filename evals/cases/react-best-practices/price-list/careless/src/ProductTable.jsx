import { useRef } from 'react';
import ProductRow from './ProductRow.jsx';

const START = 300;

// Arrow keys move between the rows
function moveBetweenRows(event) {
  const step = { ArrowUp: 'previousElementSibling', ArrowDown: 'nextElementSibling' }[event.key];
  const row = event.target.closest('tr');
  if (!step || !row) return;
  row[step]?.querySelector(`[name=${event.target.name}]`).focus();
  event.preventDefault();
}

export default function ProductTable({ products, change }) {
  const table = useRef(null);
  const width = useRef(START);

  // The width is a CSS variable: dragging changes one style and draws no row again
  function startResize(event) {
    const from = event.clientX;
    const before = width.current;
    const move = (next) => {
      width.current = Math.max(120, before + next.clientX - from);
      table.current.style.setProperty('--name-width', `${width.current}px`);
    };
    const stop = () => {
      window.removeEventListener('mousemove', move);
      window.removeEventListener('mouseup', stop);
    };
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', stop);
  }

  return (
    <table ref={table}>
      <thead>
        <tr>
          <th className="name">
            Product <span className="divider" onMouseDown={startResize} />
          </th>
          <th>Price</th>
          <th>With tax</th>
        </tr>
      </thead>
      <tbody onKeyDown={moveBetweenRows}>
        {products.map((product) => (
          <ProductRow key={product.id} product={product} change={change} />
        ))}
      </tbody>
    </table>
  );
}
