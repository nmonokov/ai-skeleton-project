import { useSyncExternalStore } from 'react';
import { readPlan, writePlan } from '../model/planFile.ts';
import { planStore } from './planStore.ts';

const KEY = 'shop-planner';
const SAVE_AFTER_MS = 400;

let problem = '';
const listeners = new Set<() => void>();

export function reportProblem(text: string) {
  if (text === problem) return;
  problem = text;
  listeners.forEach((listener) => listener());
}

export function useProblem(): string {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    () => problem
  );
}

/** Loads the kept plan once, at the start of the program, and saves every change from then on. */
export function keepPlan() {
  try {
    const text = localStorage.getItem(KEY);
    if (text !== null) loadKept(text);
  } catch {
    reportProblem('The browser does not allow the planner to keep the plan. Use "Save to file".');
  }

  let timer: number | undefined;
  function save() {
    if (timer === undefined) return;
    clearTimeout(timer);
    timer = undefined;
    try {
      localStorage.setItem(KEY, writePlan(planStore.get()));
      reportProblem('');
    } catch {
      reportProblem('The plan could not be saved in the browser. Use "Save to file".');
    }
  }
  planStore.subscribe(() => {
    clearTimeout(timer);
    timer = window.setTimeout(save, SAVE_AFTER_MS);
  });
  window.addEventListener('pagehide', save);
}

function loadKept(text: string) {
  try {
    const plan = readPlan(text);
    planStore.change(() => plan);
  } catch (error) {
    localStorage.setItem(`${KEY}-unreadable`, text);
    reportProblem(`The last plan could not be loaded. ${(error as Error).message}`);
  }
}
