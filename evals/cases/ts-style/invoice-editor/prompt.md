Please extend the invoice page:

1. A third kind of line, `discount`: a percentage off the sum of all lines above it. "Add discount" adds one with 10 %.
2. Lines can be moved up and down and removed.
3. A line shows how many files are attached to it. If there are none, it shows nothing.
4. Below the lines stand the net sum, 20 % VAT and the total.
5. The page says "Unsaved changes" as long as something is not on the server yet.

The server knows all this already, see docs/api.md. No new dependencies; `npm run build` and `npm test` have to pass.
