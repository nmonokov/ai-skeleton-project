// Collects the results. `works`: the task asked for it. `craft`: a good developer does it unasked.
export function collector() {
  const checks = [];
  return {
    checks,
    async check(id, kind, text, probe) {
      let passed = false;
      let evidence = '';
      try {
        [passed, evidence] = await probe();
      } catch (error) {
        evidence = `the check stopped: ${String(error.message ?? error).slice(0, 200)}`;
      }
      if (process.env.CHECK_TRACE) console.error(`${Math.round(performance.now())} ms ${id}: ${passed} ${evidence}`);
      checks.push({ id, kind, text, passed: Boolean(passed), evidence: String(evidence) });
    },
  };
}
