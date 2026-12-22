import { useEffect, useRef, type ReactNode } from 'react';

type TileDialogProps = { title: string; onClose: () => void; children: ReactNode };

export function TileDialog({ title, onClose, children }: TileDialogProps) {
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const element = dialog.current;
    element?.showModal();
    return () => element?.close();
  }, []);

  return (
    <dialog ref={dialog} aria-label={title} onCancel={onClose}>
      <header>
        <h2>{title}</h2>
        <button onClick={onClose}>Close</button>
      </header>
      {children}
    </dialog>
  );
}
