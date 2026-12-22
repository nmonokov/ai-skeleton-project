import { useDeferredValue, useEffect, useMemo, useState } from 'react';
import { getCustomers, getMechanics, getOrders } from './api.js';

function toRows(orders, customers, mechanics) {
  const customerNames = new Map(customers.map(({ id, name }) => [id, name]));
  const mechanicNames = new Map(mechanics.map(({ id, name }) => [id, name]));
  return orders
    .map((order) => ({
      ...order,
      customer: customerNames.get(order.customerId) ?? '',
      mechanic: mechanicNames.get(order.mechanicId) ?? '',
    }))
    .sort((a, b) => (a.createdAt < b.createdAt ? 1 : -1));
}

async function exportRows(rows) {
  const { default: ExcelJS } = await import('exceljs');
  const workbook = new ExcelJS.Workbook();
  const sheet = workbook.addWorksheet('Orders');
  sheet.addRow(['Order', 'Date', 'Customer', 'Bike', 'Mechanic', 'Status', 'Total']);
  for (const row of rows) {
    sheet.addRow([
      row.id, new Date(row.createdAt), row.customer, row.bike, row.mechanic, row.status, row.totalCents / 100,
    ]);
  }
  const url = URL.createObjectURL(new Blob([await workbook.xlsx.writeBuffer()]));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'orders.xlsx';
  link.click();
  URL.revokeObjectURL(url);
}

export default function Orders() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  const deferredQuery = useDeferredValue(query);

  useEffect(() => {
    Promise.all([getOrders(), getCustomers(), getMechanics()])
      .then((answers) => setRows(toRows(...answers)))
      .catch((reason) => setError(reason.message));
  }, []);

  const shown = useMemo(() => {
    const wanted = deferredQuery.trim().toLowerCase();
    return (rows ?? []).filter((row) => `${row.customer}\n${row.bike}`.toLowerCase().includes(wanted));
  }, [rows, deferredQuery]);

  if (error) return <p className="error">Could not load the orders: {error}</p>;
  if (!rows) return <p>Loading...</p>;
  const overdue = rows.filter((row) => row.overdue).length;
  return (
    <section>
      <h1>Orders {overdue > 0 ? <small>{overdue} overdue</small> : null}</h1>
      <input
        type="search"
        aria-label="Search by customer or bike"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      <button onClick={() => exportRows(shown).catch((reason) => setError(reason.message))}>Export to Excel</button>
      <table>
        <thead>
          <tr>
            <th>Order</th><th>Date</th><th>Customer</th><th>Bike</th><th>Mechanic</th><th>Status</th><th>Total</th>
          </tr>
        </thead>
        <tbody>
          {shown.map((row) => (
            <tr key={row.id}>
              <td>{row.id}</td>
              <td>{new Date(row.createdAt).toLocaleDateString()}</td>
              <td>{row.customer}</td>
              <td>{row.bike}</td>
              <td>{row.mechanic}</td>
              <td>{row.status}</td>
              <td>{(row.totalCents / 100).toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
