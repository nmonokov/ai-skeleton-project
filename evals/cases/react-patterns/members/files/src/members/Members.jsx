import { useEffect, useState } from 'react';
import { getMembers } from '../api.js';
import MemberRow from './MemberRow.jsx';

export default function Members() {
  const [members, setMembers] = useState([]);

  useEffect(() => {
    getMembers().then(setMembers);
  }, []);

  return (
    <section>
      <h1>Members</h1>
      <table>
        <tbody>
          {members.map((member, index) => (
            <MemberRow key={index} member={member} />
          ))}
        </tbody>
      </table>
    </section>
  );
}
