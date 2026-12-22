import { useState } from 'react';

export default function MemberRow({ member, onRemove }) {
  const [open, setOpen] = useState(false);

  return (
    <tr className={member.status}>
      <td>
        <button className="name" onClick={() => setOpen(!open)}>
          {member.name}
        </button>
        {open && <p className="details">Has {member.loans} books</p>}
      </td>
      <td>{member.status}</td>
      <td>
        <button onClick={() => onRemove(member)}>Remove</button>
      </td>
    </tr>
  );
}
