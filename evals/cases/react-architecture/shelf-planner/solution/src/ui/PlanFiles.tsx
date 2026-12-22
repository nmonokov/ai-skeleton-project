import type { ChangeEvent } from 'react';
import { readPlan, writePlan } from '../model/planFile.ts';
import { reportProblem } from '../store/keepPlan.ts';
import { planStore } from '../store/planStore.ts';

type PlanFilesProps = { onOpened: () => void };

export function PlanFiles({ onOpened }: PlanFilesProps) {
  function handleSave() {
    const plan = planStore.get();
    const address = URL.createObjectURL(new Blob([writePlan(plan)], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = address;
    link.download = `${plan.name.replace(/[^\p{L}\p{N} _-]/gu, '').trim() || 'plan'}.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(address), 1000);
  }

  async function handleOpen(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = ''; // so that the same file can be chosen again
    if (!file) return;
    try {
      const plan = readPlan(await file.text());
      planStore.change(() => plan);
      reportProblem('');
      onOpened();
    } catch (error) {
      reportProblem(`${file.name} was not opened. ${(error as Error).message}`);
    }
  }

  return (
    <>
      <button onClick={handleSave}>Save to file</button>
      <label>
        Open file <input type="file" accept=".json" onChange={handleOpen} />
      </label>
    </>
  );
}
