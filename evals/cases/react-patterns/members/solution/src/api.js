async function ask(path, options) {
  const response = await fetch(path, options);
  if (response.ok) return response;
  const { error } = await response.json().catch(() => ({}));
  throw new Error(error ?? `The server answered ${response.status}`);
}

export const getMembers = async () => (await ask('/api/members')).json();
export const removeMember = (id) => ask(`/api/members/${id}`, { method: 'DELETE' });
