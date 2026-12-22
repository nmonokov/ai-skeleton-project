import { useEffect, useState } from 'react';
import { getFigures } from '../api.ts';
import type { Days, Figures, Tile } from '../model/tiles.ts';

export type Load = { state: 'loading' } | { state: 'failed' } | { state: 'ready'; figures: Figures };

export function useFigures(tile: Tile, days: Days, round: number): Load {
  const [loaded, setLoaded] = useState<{ days: Days; load: Load } | null>(null);

  useEffect(() => {
    const stop = new AbortController();
    getFigures(tile, days, stop.signal)
      .then((figures): Load => ({ state: 'ready', figures }))
      .catch((): Load => ({ state: 'failed' }))
      .then((load) => {
        if (!stop.signal.aborted) setLoaded({ days, load });
      });
    return () => stop.abort();
  }, [tile, days, round]);

  return loaded?.days === days ? loaded.load : { state: 'loading' };
}
