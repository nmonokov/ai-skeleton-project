import { useEffect, useRef } from 'react';
import { saveProducts } from './lib/index.js';

const PAUSE = 400;

// Saves when the typing pauses, and at once when the page is hidden, closed or left.
export function useSaved(products) {
  const unsaved = useRef(null);
  const saved = useRef(products);

  useEffect(() => {
    if (saved.current === products) return;
    unsaved.current = products;
    const timer = setTimeout(save, PAUSE);
    return () => clearTimeout(timer);
  }, [products]);

  function save() {
    if (!unsaved.current) return;
    saveProducts(unsaved.current);
    saved.current = unsaved.current;
    unsaved.current = null;
  }

  useEffect(() => {
    const onHide = () => document.visibilityState === 'hidden' && save();
    window.addEventListener('pagehide', save);
    window.addEventListener('beforeunload', save);
    document.addEventListener('visibilitychange', onHide);
    return () => {
      window.removeEventListener('pagehide', save);
      window.removeEventListener('beforeunload', save);
      document.removeEventListener('visibilitychange', onHide);
      save();
    };
  }, []);
}
