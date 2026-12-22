export type FixtureKind = 'shelf' | 'table' | 'till';

export type Fixture = {
  id: number;
  kind: FixtureKind;
  label: string;
  x: number;
  y: number;
};

export type Plan = {
  name: string;
  fixtures: Fixture[];
};

export const FLOOR = { width: 1200, height: 800 };

export const SIZES: Record<FixtureKind, { width: number; height: number }> = {
  shelf: { width: 160, height: 40 },
  table: { width: 100, height: 100 },
  till: { width: 80, height: 60 },
};

export const emptyPlan: Plan = { name: 'New plan', fixtures: [] };

export function addFixture(plan: Plan, kind: FixtureKind): Plan {
  const fixture: Fixture = { id: freeId(plan), kind, label: kind, x: 40, y: 40 };
  return { ...plan, fixtures: [...plan.fixtures, fixture] };
}

export function moveFixture(plan: Plan, id: number, x: number, y: number): Plan {
  return changeFixture(plan, id, (fixture) => {
    const size = SIZES[fixture.kind];
    return {
      ...fixture,
      x: Math.round(Math.min(Math.max(x, 0), FLOOR.width - size.width)),
      y: Math.round(Math.min(Math.max(y, 0), FLOOR.height - size.height)),
    };
  });
}

export function labelFixture(plan: Plan, id: number, label: string): Plan {
  return changeFixture(plan, id, (fixture) => ({ ...fixture, label }));
}

export function removeFixture(plan: Plan, id: number): Plan {
  return { ...plan, fixtures: plan.fixtures.filter((fixture) => fixture.id !== id) };
}

function freeId(plan: Plan): number {
  return Math.max(0, ...plan.fixtures.map((fixture) => fixture.id)) + 1;
}

function changeFixture(plan: Plan, id: number, change: (fixture: Fixture) => Fixture): Plan {
  return { ...plan, fixtures: plan.fixtures.map((fixture) => (fixture.id === id ? change(fixture) : fixture)) };
}
