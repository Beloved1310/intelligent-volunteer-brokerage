"use client";
// Journey state shared by every page. The journey is a list of actions; each change
// replays the whole list on the server and keeps the result. Navigating between
// pages keeps the journey; reloading starts again from Case A. Nothing is stored
// in the browser (NFR12).
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { getEvaluation, getMeta, runJourney } from "@/lib/api";
import { describe } from "@/lib/actions";
import type { Action, Evaluation, Meta, PanelStep, Views } from "@/lib/types";

interface BrokerState {
  meta: Meta | null;
  views: Views | null;
  steps: Action[];
  busy: boolean;
  error: string;
  /** Replace the journey with these steps and rerun. */
  run: (steps: Action[]) => Promise<void>;
  /** Add one action to the journey and rerun. */
  push: (action: Action) => Promise<void>;
  undo: () => Promise<void>;
  startCaseA: () => Promise<void>;
  clearError: () => void;
  evaluation: Evaluation | null;
  loadEvaluation: () => Promise<void>;
}

const BrokerContext = createContext<BrokerState | null>(null);

export function BrokerProvider({ children }: { children: ReactNode }) {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [views, setViews] = useState<Views | null>(null);
  const [steps, setSteps] = useState<Action[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const latestRequest = useRef(0);
  const started = useRef(false);

  const run = useCallback(async (next: Action[]) => {
    if (!meta) return;
    const id = ++latestRequest.current;
    setBusy(true);
    try {
      const result = await runJourney(next, meta.default_policy);
      if (id !== latestRequest.current) return;   // a newer request superseded this one
      setViews(result);
      setSteps(next);
      setError("");
    } catch (e) {
      if (id === latestRequest.current) setError((e as Error).message);
    } finally {
      if (id === latestRequest.current) setBusy(false);
    }
  }, [meta]);

  const push = useCallback((a: Action) => run([...steps, a]), [run, steps]);
  const undo = useCallback(async () => { if (steps.length > 1) await run(steps.slice(0, -1)); }, [run, steps]);
  const startCaseA = useCallback(async () => { if (meta) await run([describe(meta.cases.A.statement)]); }, [meta, run]);

  const loadEvaluation = useCallback(async () => {
    if (evaluation) return;
    try { setEvaluation(await getEvaluation()); } catch (e) { setError((e as Error).message); }
  }, [evaluation]);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    getMeta().then(setMeta).catch((e: Error) => setError(`Could not reach the broker: ${e.message}`));
  }, []);

  useEffect(() => { if (meta && !views) void startCaseA(); }, [meta, views, startCaseA]);

  const value = useMemo<BrokerState>(() => ({
    meta, views, steps, busy, error, run, push, undo, startCaseA,
    clearError: () => setError(""), evaluation, loadEvaluation,
  }), [meta, views, steps, busy, error, run, push, undo, startCaseA, evaluation, loadEvaluation]);

  return <BrokerContext.Provider value={value}>{children}</BrokerContext.Provider>;
}

export function useBroker(): BrokerState {
  const ctx = useContext(BrokerContext);
  if (!ctx) throw new Error("useBroker must be used inside <BrokerProvider>");
  return ctx;
}

/** Meta, for components rendered only once it has loaded (see <Ready>). */
export function useMeta(): Meta {
  const { meta } = useBroker();
  if (!meta) throw new Error("useMeta used before /api/meta loaded");
  return meta;
}

/** The latest step of the journey, for components rendered inside <Ready run>. */
export function useLatestStep(): PanelStep {
  const { views } = useBroker();
  const steps = views?.panel.steps;
  if (!steps?.length) throw new Error("useLatestStep used before the first run");
  return steps[steps.length - 1];
}

/** Every step of the journey, as the engine returned it. */
export function useJourney(): PanelStep[] {
  return useBroker().views?.panel.steps ?? [];
}
