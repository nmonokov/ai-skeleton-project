import assert from 'node:assert/strict';
import { test } from 'node:test';
import { formatNumber, formatPercent, ranking, readFigures, trend } from './tiles.ts';

const days = (...values: number[]) => values.map((value, day) => ({ date: `2026-10-0${day + 1}`, value }));

test('large numbers are easy to read', () => {
  assert.equal(formatNumber(48210.4), '48,210');
});

test('a trend compares the period with the one before', () => {
  const { total, change } = trend(days(10, 10, 15, 10));
  assert.deepEqual([total, change], [25, 0.25]);
});

test('without sales in the period before there is no comparison', () => {
  assert.equal(formatPercent(trend(days(0, 0, 15, 10)).change), 'no comparison');
});

test('a ranking starts with the best entry', () => {
  const [best] = ranking([{ name: 'Tea', value: 1 }, { name: 'Coffee', value: 3 }], 6);
  assert.deepEqual(best, { name: 'Coffee', value: 3, share: 0.5 });
});

test('an incomplete answer is refused', () => {
  assert.throws(() => readFigures('trend', { days: null }));
  assert.throws(() => readFigures('map', {}));
});
