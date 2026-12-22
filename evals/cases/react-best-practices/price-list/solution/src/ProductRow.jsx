import { memo } from 'react';
import { formatMoney } from './lib/index.js';

const TAX = 1.19;

function ProductRow({ product, change }) {
  const price = Number(product.price);
  return (
    <tr>
      <td className="name">
        <input name="name" value={product.name} onChange={(event) => change(product.id, 'name', event.target.value)} />
      </td>
      <td>
        <input name="price" value={product.price} onChange={(event) => change(product.id, 'price', event.target.value)} />
      </td>
      <td className="taxed">{Number.isNaN(price) ? 'not a number' : formatMoney(price * TAX)}</td>
    </tr>
  );
}

export default memo(ProductRow);
