const KEY = 'support-desk.prefs';
const DEFAULTS = { showAgents: true };

export function readPrefs() {
  return { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) ?? '{}') };
}

export function writePrefs(prefs) {
  localStorage.setItem(KEY, JSON.stringify(prefs));
}
