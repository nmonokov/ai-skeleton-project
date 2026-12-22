import http from 'node:http';
import { handle } from './routes.js';

const port = process.env.PORT ?? 3000;
http.createServer(handle).listen(port, () => console.log(`listening on ${port}`));
