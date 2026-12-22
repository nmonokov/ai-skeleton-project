async function get(path) {
  const response = await fetch(`/api${path}`);
  if (!response.ok) throw new Error(`${path} answered ${response.status}`);
  return response.json();
}

export const getMachines = () => get('/machines');
