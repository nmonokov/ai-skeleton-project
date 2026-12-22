import { useEffect, useState } from 'react';
import ExcelJS from 'exceljs';
import { getCustomers, getMechanics, getOrders } from './api.js';

async function exportRows(rows) {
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
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');

  useEffect(() => {
    async function load() {
      const orders = await getOrders();
      const customers = await getCustomers();
      const mechanics = await getMechanics();
      setData({ orders, customers, mechanics });
    }
    load();
  }, []);

  if (!data) return <p>Loading...</p>;
  const nameIn = (people, id) => people.find((person) => person.id === id)?.name ?? '';
  const rows = [...data.orders]
    .sort((a, b) => new Date(b.createdAt) - new Date(a.createdAt))
    .map((order) => ({
      ...order,
      customer: nameIn(data.customers, order.customerId),
      mechanic: nameIn(data.mechanics, order.mechanicId),
    }));
  const shown = rows.filter((row) => `${row.customer} ${row.bike}`.toLowerCase().includes(query.toLowerCase()));
  const overdue = rows.filter((row) => row.overdue).length;
  return (
    <section>
      <h1>Orders {overdue && <small>{overdue} overdue</small>}</h1>
      {error}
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
