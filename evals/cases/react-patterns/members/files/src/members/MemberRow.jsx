import { useState } from 'react';

export default function MemberRow({ member }) {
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
    </tr>
  );
}
