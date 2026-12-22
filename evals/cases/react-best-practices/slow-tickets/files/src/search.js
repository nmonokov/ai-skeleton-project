// The text a ticket is found by: its title and the name of its agent.
export function buildIndex(tickets, agents) {
  const index = {};
  for (const ticket of tickets) {
    const agent = agents.find((candidate) => candidate.id === ticket.agentId);
    index[ticket.id] = `${ticket.title} ${agent ? agent.name : ''}`.toLowerCase();
  }
  return index;
}

// Splits a text into pieces, so that the found ones can be marked.
export function split(text, query) {
  if (!query) return [{ text, found: false }];
  const pattern = new RegExp(`(${query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
  return text.split(pattern).map((piece, position) => ({ text: piece, found: position % 2 === 1 }));
}
