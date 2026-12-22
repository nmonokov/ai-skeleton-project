export async function getMembers() {
  const response = await fetch('/api/members');
  if (!response.ok) throw new Error(`The server answered ${response.status}`);
  return response.json();
}
