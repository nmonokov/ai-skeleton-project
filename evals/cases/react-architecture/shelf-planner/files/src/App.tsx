import { useState } from 'react';
import { Floor } from './ui/Floor.tsx';
import { Toolbar } from './ui/Toolbar.tsx';

export default function App() {
  const [selectedId, setSelectedId] = useState<number | null>(null);
  return (
    <main>
      <Toolbar selectedId={selectedId} />
      <Floor selectedId={selectedId} onSelect={setSelectedId} />
    </main>
  );
}
