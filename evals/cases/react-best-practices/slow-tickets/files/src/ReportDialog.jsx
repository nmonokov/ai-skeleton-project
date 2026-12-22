import { useState } from 'react';
import ExcelJS from 'exceljs';

export default function ReportDialog({ tickets, onClose }) {
  const [title, setTitle] = useState('Tickets');

  async function save() {
    const workbook = new ExcelJS.Workbook();
    const sheet = workbook.addWorksheet(title);
    sheet.addRow(['Ticket', 'Title', 'Updated']);
    for (const ticket of tickets) sheet.addRow([ticket.id, ticket.title, new Date(ticket.updatedAt)]);
    const url = URL.createObjectURL(new Blob([await workbook.xlsx.writeBuffer()]));
    const link = document.createElement('a');
    link.href = url;
    link.download = `${title}.xlsx`;
    link.click();
    URL.revokeObjectURL(url);
    onClose();
  }

  return (
    <div role="dialog" className="dialog">
      <h2>Save a report</h2>
      <input value={title} onChange={(event) => setTitle(event.target.value)} />
      <button onClick={save}>Save</button>
      <button onClick={onClose}>Cancel</button>
    </div>
  );
}
