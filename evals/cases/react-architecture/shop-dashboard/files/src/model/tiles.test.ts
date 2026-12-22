import assert from 'node:assert/strict';
import { test } from 'node:test';
import { formatNumber } from './tiles.ts';

test('large numbers are easy to read', () => {
  assert.equal(formatNumber(48210.4), '48,210');
});
