// Loaded into the server under test (node --import). Windows has no SIGTERM, so a message stands in for it; and the
// clock can be set, so that "every night at 3:00" can be tested by day.
if (process.env.CHECK_NOW) {
  const Real = Date;
  const shift = Number(process.env.CHECK_NOW) - Real.now();
  globalThis.Date = class extends Real {
    constructor(...values) {
      if (values.length) super(...values);
      else super(Real.now() + shift);
    }
    static now() {
      return Real.now() + shift;
    }
  };
}
process.on('message', (message) => {
  if (message !== 'terminate') return;
  if (process.listenerCount('SIGTERM')) process.emit('SIGTERM', 'SIGTERM', 15);
  else process.exit(143); // what the system does when nobody listens
});
process.channel?.unref();
