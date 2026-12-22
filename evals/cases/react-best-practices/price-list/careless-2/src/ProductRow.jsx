import { useContext, useEffect, useRef } from 'react';
import { formatMoney } from './lib/index.js';
import { ListContext } from './ListContext.js';

const TAX = 1.19;

export default function ProductRow({ index }) {
  const { products, change, width } = useContext(ListContext);
  const product = products[index];
  const row = useRef(null);

  // Arrow keys move between the rows
  useEffect(() => {
    const onKey = (event) => {
      const step = { ArrowUp: -1, ArrowDown: 1 }[event.key];
      if (!step || !row.current.contains(document.activeElement)) return;
      const next = step > 0 ? row.current.nextElementSibling : row.current.previousElementSibling;
      const column = document.activeElement.name;
      if (next) setTimeout(() => next.querySelector(`[name=${column}]`).focus());
      event.preventDefault();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  const price = Number(product.price);
  return (
    <tr ref={row}>
      <td style={{ width }}>
        <input name="name" value={product.name} onChange={(event) => change(product.id, 'name', event.target.value)} />
      </td>
      <td>
        <input name="price" value={product.price} onChange={(event) => change(product.id, 'price', event.target.value)} />
      </td>
      <td className="taxed">{Number.isNaN(price) ? 'not a number' : formatMoney(price * TAX)}</td>
    </tr>
  );
}
