import assert from 'node:assert/strict';
import { test } from 'node:test';
import { addCall, applyEvent, EMPTY_ROOM, formatAge, readEvent, SHOWN_CALLS, type Call } from './calls.ts';

test('the newest call stands first, and old ones leave', () => {
  let calls: Call[] = [];
  for (let id = 1; id <= 7; id += 1) calls = addCall(calls, { id, ticket: `A${id}`, desk: 1, at: 0 });
  assert.equal(calls[0].id, 7);
  assert.equal(calls.length, SHOWN_CALLS);
});

test('a repeated call is shown once', () => {
  const call = { id: 1, ticket: 'A1', desk: 1, at: 0 };
  assert.deepEqual(addCall([call], call), [call]);
});

test('a closed desk opens with its next call', () => {
  const closed = applyEvent(EMPTY_ROOM, { type: 'closed', desk: 2, reason: 'Lunch' });
  assert.equal(closed.closed.length, 1);
  assert.deepEqual(applyEvent(closed, { type: 'called', id: 1, ticket: 'A1', desk: 2, at: 0 }).closed, []);
});

test('messages this version does not know are left out', () => {
  assert.equal(readEvent('{"type":"music"}'), null);
  assert.equal(readEvent('half a mess'), null);
});

test('an age is never negative', () => {
  assert.equal(formatAge(5000, 1000), '0 s ago');
  assert.equal(formatAge(0, 185000), '3 min ago');
});
