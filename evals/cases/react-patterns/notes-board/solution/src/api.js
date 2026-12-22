async function ask(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) throw new Error(`The server answered ${response.status}`);
  return response;
}

export const getNotes = async () => (await ask('/api/notes')).json();

export const moveNote = (id, place) =>
  ask(`/api/notes/${id}`, {
    method: 'PUT',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(place),
  });
