export const getMembers = async () => (await fetch('/api/members')).json();
export const removeMember = (id) => fetch(`/api/members/${id}`, { method: 'DELETE' });
