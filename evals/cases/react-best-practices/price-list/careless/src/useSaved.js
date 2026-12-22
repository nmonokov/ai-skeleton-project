import { useEffect } from 'react';
import { saveProducts } from './lib/index.js';

export function useSaved(products) {
  useEffect(() => {
    const timer = setTimeout(() => saveProducts(products), 500);
    return () => clearTimeout(timer);
  }, [products]);
}
