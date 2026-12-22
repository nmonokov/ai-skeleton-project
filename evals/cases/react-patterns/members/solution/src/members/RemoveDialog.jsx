import { useState } from 'react';
import { removeMember } from '../api.js';
import Dialog from '../ui/Dialog.jsx';

export default function RemoveDialog({ member, onRemoved, onClose }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function remove() {
    setBusy(true);
    setError('');
    try {
      await removeMember(member.id);
      onClose();
      onRemoved(member.id);
    } catch (reason) {
      setError(reason.message);
      setBusy(false);
    }
  }

  return (
    <Dialog
      title="Remove member"
      onClose={onClose}
      actions={
        <>
          <button onClick={onClose}>Cancel</button>
          <button onClick={remove} disabled={busy}>
            Remove
          </button>
        </>
      }
    >
      <p>Remove {member.name ?? 'this member'}? This cannot be undone.</p>
      {error && <p className="error">{error}</p>}
    </Dialog>
  );
}
