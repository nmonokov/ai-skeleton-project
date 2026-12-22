import { useRef, type PointerEvent } from 'react';
import { FLOOR, moveFixture, SIZES, type Fixture } from '../model/plan.ts';
import { planStore, usePlan } from '../store/planStore.ts';

type FloorProps = { selectedId: number | null; onSelect: (id: number) => void };

export function Floor({ selectedId, onSelect }: FloorProps) {
  const plan = usePlan();
  return (
    <div className="floor" style={{ width: FLOOR.width, height: FLOOR.height }}>
      {plan.fixtures.map((fixture) => (
        <FixtureBox
          key={fixture.id}
          fixture={fixture}
          isSelected={fixture.id === selectedId}
          onSelect={() => onSelect(fixture.id)}
        />
      ))}
    </div>
  );
}

type FixtureBoxProps = { fixture: Fixture; isSelected: boolean; onSelect: () => void };

function FixtureBox({ fixture, isSelected, onSelect }: FixtureBoxProps) {
  const grip = useRef<{ x: number; y: number } | null>(null);

  function handlePointerDown(event: PointerEvent<HTMLDivElement>) {
    event.currentTarget.setPointerCapture(event.pointerId);
    grip.current = { x: event.clientX - fixture.x, y: event.clientY - fixture.y };
    onSelect();
  }

  function handlePointerMove(event: PointerEvent<HTMLDivElement>) {
    if (!grip.current) return;
    const { x, y } = grip.current;
    planStore.change((plan) => moveFixture(plan, fixture.id, event.clientX - x, event.clientY - y));
  }

  function handlePointerEnd() {
    grip.current = null;
  }

  return (
    <div
      className={`fixture ${fixture.kind}${isSelected ? ' selected' : ''}`}
      data-id={fixture.id}
      style={{ left: fixture.x, top: fixture.y, ...SIZES[fixture.kind] }}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerEnd}
      onPointerCancel={handlePointerEnd}
    >
      {fixture.label}
    </div>
  );
}
