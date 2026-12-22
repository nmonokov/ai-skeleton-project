import ExcelJS from 'exceljs';

export async function exportExcel(products) {
  const workbook = new ExcelJS.Workbook();
  const sheet = workbook.addWorksheet('Prices');
  sheet.addRow(['Product', 'Price', 'With tax']);
  for (const { name, price } of products) sheet.addRow([name, Number(price), Number(price) * 1.19]);
  const url = URL.createObjectURL(new Blob([await workbook.xlsx.writeBuffer()]));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'prices.xlsx';
  link.click();
  URL.revokeObjectURL(url);
}
