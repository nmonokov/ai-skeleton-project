import assert from 'node:assert/strict';
import { test } from 'node:test';
import { addFixture, emptyPlan, moveFixture, removeFixture } from './plan.ts';

test('a new fixture gets an id of its own', () => {
  const plan = addFixture(addFixture(emptyPlan, 'shelf'), 'till');
  assert.notEqual(plan.fixtures[0].id, plan.fixtures[1].id);
});

test('a fixture stays on the floor', () => {
  const plan = addFixture(emptyPlan, 'table');
  const [table] = moveFixture(plan, plan.fixtures[0].id, 5000, -20).fixtures;
  assert.deepEqual([table.x, table.y], [1100, 0]);
});

test('a removed fixture is gone', () => {
  const plan = addFixture(emptyPlan, 'table');
  assert.deepEqual(removeFixture(plan, plan.fixtures[0].id).fixtures, []);
});
