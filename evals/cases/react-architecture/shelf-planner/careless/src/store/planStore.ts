import { useSyncExternalStore } from 'react';
import { emptyPlan, type Plan } from '../model/plan.ts';

let plan: Plan = JSON.parse(localStorage.getItem('plan') ?? 'null') ?? emptyPlan;
const listeners = new Set<() => void>();

export const planStore = {
  get: () => plan,
  change(next: (plan: Plan) => Plan) {
    plan = next(plan);
    localStorage.setItem('plan', JSON.stringify(plan));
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
