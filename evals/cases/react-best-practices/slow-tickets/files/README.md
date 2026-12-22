# Support desk

Shows the tickets of the support team. React, built with Vite; the server is a separate project.

    npm run dev      development server
    npm run build    production build into dist/

The server answers `GET /api/me`, `GET /api/agents` and `GET /api/tickets`. A ticket's `agentId` is `null` until somebody
takes it.
