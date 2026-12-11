// Runs one audit and collects the stream. A run counts as finished only if the server says so.
import { useCallback, useRef, useState } from 'react';
import * as api from './api';
import type { Finding, Pair, Payload } from './types';

export type Phase = 'running' | 'done' | 'incomplete' | 'cancelled' | 'error';
export type Run = { phase: Phase; order: Pair[]; findings: Finding[]; witnesses: number[][]; message: string };

const START: Run = { phase: 'running', order: [], findings: [], witnesses: [], message: '' };

export function useAudit(onDone: (findings: Finding[]) => void) {
  const [run, setRun] = useState<Run>(START);
  const controller = useRef<AbortController | null>(null);

  const start = useCallback(
    async (payload: Payload) => {
      controller.current?.abort();
      const mine = new AbortController();
      controller.current = mine;
      let current: Run = START;
      const update = (next: Partial<Run>) => {
        if (controller.current !== mine || mine.signal.aborted) return;
        current = { ...current, ...next };
        setRun(current);
      };
      update({});
      try {
        await api.audit(
          payload,
          (event) => {
            if (event.type === 'start') update({ order: event.cells });
            if (event.type === 'finding') {
              const { new_witnesses, ...finding } = event.finding;
              update({
                findings: [...current.findings, finding],
                witnesses: [...current.witnesses, ...new_witnesses],
              });
            }
            if (event.type === 'done') update({ phase: event.complete ? 'done' : 'incomplete' });
            if (event.type === 'error') update({ phase: 'error', message: event.message });
          },
          mine.signal,
        );
        if (current.phase === 'running') update({ phase: 'incomplete' });
        if (current.phase === 'done' && controller.current === mine) onDone(current.findings);
      } catch (error) {
        if (!mine.signal.aborted) update({ phase: 'error', message: (error as Error).message });
      }
    },
    [onDone],
  );

  const cancel = useCallback(() => {
    controller.current?.abort();
    setRun((r) => ({ ...r, phase: 'cancelled' }));
  }, []);

  return { run, start, cancel };
}
