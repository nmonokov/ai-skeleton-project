import { useState } from 'react';
import { useProblem } from './store/keepPlan.ts';
import { Floor } from './ui/Floor.tsx';
import { PlanFiles } from './ui/PlanFiles.tsx';
import { Toolbar } from './ui/Toolbar.tsx';

export default function App() {
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const problem = useProblem();
  return (
    <main>
      <Toolbar selectedId={selectedId} />
      <PlanFiles onOpened={() => setSelectedId(null)} />
      {problem ? <p role="alert">{problem}</p> : null}
      <Floor selectedId={selectedId} onSelect={setSelectedId} />
    </main>
  );
}
