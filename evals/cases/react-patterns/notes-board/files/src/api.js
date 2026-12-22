export async function getNotes() {
  const response = await fetch('/api/notes');
  if (!response.ok) throw new Error(`The server answered ${response.status}`);
  return response.json();
}
