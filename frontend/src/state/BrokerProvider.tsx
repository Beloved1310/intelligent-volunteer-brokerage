"use client";
// The server replays this action list after each change. Navigation keeps it; reloads start at Case A.
// `confirmed` is the latest successful run; `intended` also includes actions still in flight.
// New actions extend `intended`. Only the newest response wins; failures restore `confirmed`.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { getEvaluation, getMeta, runJourney } from "@/lib/api";
import type { Action, CoordinatorStep, Evaluation, Meta, PanelStep, VolunteerStep, Views } from "@/lib/types";

interface BrokerState {
  meta: Meta | null;
  views: Views | null;
  /** The journey the current `views` were computed from. */
  steps: Action[];
  busy: boolean;
  /** How long the last successful run took, end to end, in milliseconds; null before any run. */
  lastRunMs: number | null;
  /** When the last successful run finished (Date.now()), so a page can show what was just worked out. */
  lastRunAt: number | null;
  error: string;
  /** Replace the journey with these steps and rerun. Resolves true if the engine answered. */
  run: (steps: Action[]) => Promise<boolean>;
  /** Add one action to the journey and rerun. */
  push: (action: Action) => Promise<boolean>;
  undo: () => Promise<boolean>;
  /** Empty the journey: no request, no results, anything in flight discarded (decision 09). */
  startOver: () => void;
  /** Try again after a failure: reload /api/meta if it never arrived, else rerun the journey. */
  retry: () => Promise<void>;
  clearError: () => void;
  evaluation: Evaluation | null;
  loadEvaluation: () => Promise<boolean>;
}

const BrokerContext = createContext<BrokerState | null>(null);

const messageOf = (e: unknown) => (e instanceof Error ? e.message : String(e));

export function BrokerProvider({ children }: { children: ReactNode }) {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [views, setViews] = useState<Views | null>(null);
  const [steps, setSteps] = useState<Action[]>([]);
  const [busy, setBusy] = useState(false);
  const [lastRunMs, setLastRunMs] = useState<number | null>(null);
  const [lastRunAt, setLastRunAt] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);

  const latestRequest = useRef(0);
  const confirmed = useRef<Action[]>([]);
  const intended = useRef<Action[]>([]);
  const evaluationRequest = useRef<Promise<boolean> | null>(null);
  const run = useCallback(async (next: Action[]): Promise<boolean> => {
    if (!meta) return false;
    const id = ++latestRequest.current;
    intended.current = next;
    setBusy(true);
    const started = performance.now();
    try {
      const result = await runJourney(next, meta.default_policy);
      if (id !== latestRequest.current) return false;   // a newer request superseded this one
      setLastRunMs(Math.round(performance.now() - started));
      setLastRunAt(Date.now());
      confirmed.current = next;
      setViews(result);
      setSteps(next);
      setError("");
      return true;
    } catch (e) {
      if (id === latestRequest.current) {
        intended.current = confirmed.current;
        setError(messageOf(e));
      }
      return false;
    } finally {
      if (id === latestRequest.current) setBusy(false);
    }
  }, [meta]);

  const push = useCallback((a: Action) => run([...intended.current, a]), [run]);

  const undo = useCallback(async () => {
    const current = intended.current;
    return current.length > 1 ? run(current.slice(0, -1)) : false;
  }, [run]);

  // Back to before any request. A run still in flight is discarded: its id is no longer the latest.
  const startOver = useCallback(() => {
    latestRequest.current += 1;
    confirmed.current = [];
    intended.current = [];
    setViews(null);
    setSteps([]);
    setBusy(false);
    setError("");
  }, []);

  const loadMeta = useCallback(async () => {
    try {
      setMeta(await getMeta());
      setError("");
    } catch (e) {
      setError(`Could not load the broker: ${messageOf(e)}`);
    }
  }, []);

  const retry = useCallback(async () => {
    setError("");
    if (!meta) await loadMeta();
    else if (confirmed.current.length) await run(confirmed.current);
  }, [meta, loadMeta, run]);

  const loadEvaluation = useCallback(() => {
    if (evaluation) return Promise.resolve(true);
    evaluationRequest.current ??= getEvaluation()
      .then((e) => { setEvaluation(e); return true; })
      .catch((e: unknown) => { setError(messageOf(e)); return false; })
      .finally(() => { evaluationRequest.current = null; });
    return evaluationRequest.current;
  }, [evaluation]);

  const clearError = useCallback(() => setError(""), []);

  // Load the vocabulary once (StrictMode mounts effects twice in development).
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void loadMeta();
  }, [loadMeta]);

  // Nothing runs until the volunteer sends a request (decision 09): every result follows from an input.

  const value = useMemo<BrokerState>(() => ({
    meta, views, steps, busy, lastRunMs, lastRunAt, error, run, push, undo, startOver, retry, clearError,
    evaluation, loadEvaluation,
  }), [meta, views, steps, busy, lastRunMs, lastRunAt, error, run, push, undo, startOver, retry, clearError, evaluation, loadEvaluation]);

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

function latest<T>(steps: T[] | undefined, hook: string): T {
  if (!steps?.length) throw new Error(`${hook} used before the first run`);
  return steps[steps.length - 1];
}

/** The latest step for the panel (the demonstration and inspection pages), inside <Ready run>. */
export function useLatestStep(): PanelStep {
  return latest(useBroker().views?.panel.steps, "useLatestStep");
}

/** The latest step as the volunteer sees it: plain language only (NFR13). */
export function useVolunteerStep(): VolunteerStep {
  return latest(useBroker().views?.volunteer.steps, "useVolunteerStep");
}

/** The latest step as the coordinator sees it: never the volunteer's own words (NFR12). */
export function useCoordinatorStep(): CoordinatorStep {
  return latest(useBroker().views?.coordinator.steps, "useCoordinatorStep");
}

/** Every step of the journey, as the engine returned it. */
export function useJourney(): PanelStep[] {
  return useBroker().views?.panel.steps ?? [];
}
