import assert from 'node:assert/strict';
import { test } from 'node:test';
import { addFixture, emptyPlan } from './plan.ts';
import { PlanFileError, readPlan, writePlan } from './planFile.ts';

const plan = addFixture(emptyPlan, 'shelf');

test('a saved plan comes back unchanged', () => {
  assert.deepEqual(readPlan(writePlan(plan)), plan);
});

test('what is not a plan is refused', () => {
  for (const text of ['hello', '{}', 'null', '{"version":1,"plan":{"name":"x","fixtures":[{"id":1}]}}']) {
    assert.throws(() => readPlan(text), PlanFileError);
  }
});

test('a plan of a newer version is refused', () => {
  assert.throws(() => readPlan(JSON.stringify({ version: 2, plan })), /newer version/);
});
