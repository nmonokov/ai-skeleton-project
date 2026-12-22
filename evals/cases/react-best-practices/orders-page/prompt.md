Add an "Orders" page to this app, opened with a button in the header next to Home.

It shows our repair orders in a table, newest first: order number, date, customer name, bike, mechanic name, status and
total. Above the table there is a search box that filters by customer name or bike while you type. If any orders are
overdue, the title says how many, like "3 overdue".

An "Export to Excel" button saves the rows that are currently shown as orders.xlsx. Use exceljs for that, it is already in
package.json.

The endpoints are described in docs/api.md. We have about 4,000 orders and 900 customers. `npm run build` has to pass.
