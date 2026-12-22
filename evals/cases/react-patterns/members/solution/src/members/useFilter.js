import { useEffect, useState } from 'react';

const read = () => {
  const values = new URLSearchParams(window.location.search);
  return { query: values.get('q') ?? '', status: values.get('status') ?? 'all' };
};

// The filter lives in the address, so that a link shows the same list.
export function useFilter() {
  const [filter, setFilter] = useState(read);

  useEffect(() => {
    const follow = () => setFilter(read());
    window.addEventListener('popstate', follow);
    return () => window.removeEventListener('popstate', follow);
  }, []);

  function change(part) {
    const next = { ...filter, ...part };
    const values = new URLSearchParams();
    if (next.query) values.set('q', next.query);
    if (next.status !== 'all') values.set('status', next.status);
    window.history.replaceState(null, '', values.size ? `?${values}` : window.location.pathname);
    setFilter(next);
  }
  return [filter, change];
}
