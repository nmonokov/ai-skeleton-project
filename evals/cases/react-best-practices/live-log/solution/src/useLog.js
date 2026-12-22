import { useEffect, useState } from 'react';
import { getLog } from './api.js';

const EVERY = 1000;
const KEEP = 2000;

// The latest messages. The next question starts only after the last answer, because an answer can take seconds.
export function useLog() {
  const [messages, setMessages] = useState([]);
  const [error, setError] = useState('');

  useEffect(() => {
    let open = true;
    let timer;
    let last = 0;
    async function ask() {
      try {
        const more = await getLog(last);
        if (!open) return;
        setError('');
        if (more.length) {
          last = more.at(-1).id;
          setMessages((all) => [...all, ...more].slice(-KEEP));
        }
      } catch (reason) {
        if (open) setError(reason.message);
      }
      if (open) timer = setTimeout(ask, EVERY);
    }
    ask();
    return () => {
      open = false;
      clearTimeout(timer);
    };
  }, []);

  return { messages, error };
}
