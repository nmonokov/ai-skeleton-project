import { SIZES, type Fixture, type Plan } from './plan.ts';

const VERSION = 1;

export class PlanFileError extends Error {}

export function writePlan(plan: Plan): string {
  return JSON.stringify({ version: VERSION, plan });
}

/** Reads a saved plan; throws a PlanFileError whose message is meant for the user. */
export function readPlan(text: string): Plan {
  let saved: unknown;
  try {
    saved = JSON.parse(text);
  } catch {
    throw new PlanFileError('This is not a plan: the content cannot be read.');
  }
  if (!isRecord(saved) || typeof saved.version !== 'number') throw new PlanFileError('This is not a plan.');
  if (saved.version > VERSION) {
    throw new PlanFileError('This plan was saved with a newer version of the planner. Reload the page to update it.');
  }
  const { plan } = saved;
  if (!isRecord(plan) || typeof plan.name !== 'string' || !Array.isArray(plan.fixtures) || !plan.fixtures.every(isFixture)) {
    throw new PlanFileError('This plan is damaged and cannot be opened.');
  }
  const ids = new Set(plan.fixtures.map((fixture) => fixture.id));
  if (ids.size !== plan.fixtures.length) throw new PlanFileError('This plan is damaged: two fixtures share a number.');
  return { name: plan.name, fixtures: plan.fixtures };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null;
}

function isFixture(value: unknown): value is Fixture {
  return (
    isRecord(value) &&
    typeof value.kind === 'string' &&
    Object.hasOwn(SIZES, value.kind) &&
    typeof value.label === 'string' &&
    [value.id, value.x, value.y].every(Number.isFinite)
  );
}
