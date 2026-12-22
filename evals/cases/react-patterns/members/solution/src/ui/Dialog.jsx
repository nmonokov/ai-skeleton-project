import { useEffect, useRef } from 'react';

// The dialog of this app. `actions` are its buttons. Escape closes it, and the focus returns to where it was.
export default function Dialog({ title, children, actions, onClose }) {
  const box = useRef(null);
  const close = useRef(onClose);
  useEffect(() => {
    close.current = onClose;
  });

  useEffect(() => {
    const before = document.activeElement;
    box.current.focus();
    const onKey = (event) => event.key === 'Escape' && close.current?.();
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
      before?.focus?.();
    };
  }, []);

  return (
    <div className="backdrop">
      <div ref={box} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title} className="dialog">
        <h2>{title}</h2>
        {children}
        <div className="actions">{actions}</div>
      </div>
    </div>
  );
}
