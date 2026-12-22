import { addFixture, labelFixture, removeFixture, type FixtureKind } from '../model/plan.ts';
import { planStore, usePlan } from '../store/planStore.ts';

const KINDS: { kind: FixtureKind; text: string }[] = [
  { kind: 'shelf', text: 'Add shelf' },
  { kind: 'table', text: 'Add table' },
  { kind: 'till', text: 'Add till' },
];

export function Toolbar({ selectedId }: { selectedId: number | null }) {
  const plan = usePlan();
  const selected = plan.fixtures.find((fixture) => fixture.id === selectedId);
  return (
    <header className="toolbar">
      <input
        aria-label="Name of the plan"
        value={plan.name}
        onChange={(event) => planStore.change((plan) => ({ ...plan, name: event.target.value }))}
      />
      {KINDS.map(({ kind, text }) => (
        <button key={kind} onClick={() => planStore.change((plan) => addFixture(plan, kind))}>
          {text}
        </button>
      ))}
      {selected ? (
        <>
          <input
            aria-label="Name of the fixture"
            value={selected.label}
            onChange={(event) => planStore.change((plan) => labelFixture(plan, selected.id, event.target.value))}
          />
          <button onClick={() => planStore.change((plan) => removeFixture(plan, selected.id))}>Remove</button>
        </>
      ) : null}
    </header>
  );
}
