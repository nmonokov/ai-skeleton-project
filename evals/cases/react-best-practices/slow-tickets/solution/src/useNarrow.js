import { useEffect, useState } from 'react';

const isNarrow = () => window.innerWidth < 800;

export function useNarrow() {
  const [narrow, setNarrow] = useState(isNarrow);

  useEffect(() => {
    const update = () => setNarrow(isNarrow());
    window.addEventListener('resize', update);
    return () => window.removeEventListener('resize', update);
  }, []);

  return narrow;
}
