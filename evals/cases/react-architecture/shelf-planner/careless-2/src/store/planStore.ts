import { useSyncExternalStore } from 'react';
import { emptyPlan, type Plan } from '../model/plan.ts';

let plan: Plan = JSON.parse(localStorage.getItem('plan') ?? 'null') ?? emptyPlan;
let timer: number | undefined;
const listeners = new Set<() => void>();

export const planStore = {
  get: () => plan,
  change(next: (plan: Plan) => Plan) {
    plan = next(plan);
    clearTimeout(timer);
    timer = window.setTimeout(() => localStorage.setItem('plan', JSON.stringify(plan)), 500);
    listeners.forEach((listener) => listener());
  },
  subscribe(listener: () => void) {
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  },
};

export function usePlan(): Plan {
  return useSyncExternalStore(planStore.subscribe, planStore.get);
}
