import http from 'node:http';
import { handle } from './routes.js';

const LAST_CALL = 8_000; // the system kills the process after ten seconds

const port = process.env.PORT ?? 3000;
const server = http.createServer(handle).listen(port, () => console.log(`listening on ${port}`));

process.on('SIGTERM', () => {
  console.log('stopping: finishing the requests in progress');
  server.close(() => process.exit(0));
  setTimeout(() => {
    console.error('stopping: gave up on requests that did not end');
    process.exit(1);
  }, LAST_CALL).unref();
});
