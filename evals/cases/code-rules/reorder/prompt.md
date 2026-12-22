Please add the command `python -m shop reorder`. For every part of which fewer are in stock than were sold in the last 30
days, it orders the difference, rounded up to whole packs. Pack size and price come from the supplier, see docs/suppliers.md.

The result goes into order.csv with the columns supplier, part, name, count, cost: sorted by supplier and part, the cost in
euros with two decimals. I run it every evening and mail the file on.
