import assert from 'node:assert/strict';
import { test } from 'node:test';
import { addCall, SHOWN_CALLS, type Call } from './calls.ts';

test('the newest call stands first, and old ones leave', () => {
  let calls: Call[] = [];
  for (let id = 1; id <= 7; id += 1) calls = addCall(calls, { id, ticket: `A${id}`, desk: 1, at: 0 });
  assert.equal(calls[0].id, 7);
  assert.equal(calls.length, SHOWN_CALLS);
});
