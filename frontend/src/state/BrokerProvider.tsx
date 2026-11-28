"use client";
// The server replays this action list after each change. Navigation keeps it; reloads start at Case A.
// `confirmed` is the latest successful run; `intended` also includes actions still in flight.
// New actions extend `intended`. Only the newest response wins; failures restore `confirmed`.
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { getEvaluation, getMeta, runJourney } from "@/lib/api";
import { describe } from "@/lib/actions";
import type { Action, CoordinatorStep, Evaluation, Meta, PanelStep, VolunteerStep, Views } from "@/lib/types";

interface BrokerState {
  meta: Meta | null;
  views: Views | null;
  /** The journey the current `views` were computed from. */
  steps: Action[];
  /** False for the automatic Case A opening and after Start over; true once a person has acted
   *  (sent a request, corrected a value, applied a change). The coordinator page waits for this.
   *  It lives only in memory, like the journey: nothing is stored (NFR12). */
  hasVolunteerInput: boolean;
  busy: boolean;
  error: string;
  /** Replace the journey with these steps and rerun. Resolves true if the engine answered. */
  run: (steps: Action[]) => Promise<boolean>;
  /** Add one action to the journey and rerun. */
  push: (action: Action) => Promise<boolean>;
  undo: () => Promise<boolean>;
  startCaseA: () => Promise<boolean>;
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
  const [hasVolunteerInput, setHasVolunteerInput] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);

  const latestRequest = useRef(0);
  const confirmed = useRef<Action[]>([]);
  const intended = useRef<Action[]>([]);
  const evaluationRequest = useRef<Promise<boolean> | null>(null);
  const actedOnConfirmed = useRef(false);   // whether the confirmed journey includes a person's input

  /** Replay `next`. `acted`: whether this journey includes something a person did. */
  const execute = useCallback(async (next: Action[], acted: boolean): Promise<boolean> => {
    if (!meta) return false;
    const id = ++latestRequest.current;
    intended.current = next;
    setBusy(true);
    try {
      const result = await runJourney(next, meta.default_policy);
      if (id !== latestRequest.current) return false;   // a newer request superseded this one
      confirmed.current = next;
      actedOnConfirmed.current = acted;
      setViews(result);
      setSteps(next);
      setHasVolunteerInput(acted);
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

  const run = useCallback((next: Action[]) => execute(next, true), [execute]);

  const push = useCallback((a: Action) => run([...intended.current, a]), [run]);

  const undo = useCallback(async () => {
    const current = intended.current;
    return current.length > 1 ? run(current.slice(0, -1)) : false;
  }, [run]);

  // The opening, and Start over: Case A on screen, but nobody has asked for anything yet.
  const startCaseA = useCallback(
    async () => (meta ? execute([describe(meta.cases.A.statement)], false) : false), [meta, execute]);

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
    else if (confirmed.current.length) await execute(confirmed.current, actedOnConfirmed.current);
    else await startCaseA();
  }, [meta, loadMeta, execute, startCaseA]);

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

  // Open on Case A, already run. Only once: after a failure, `retry` takes over.
  const opened = useRef(false);
  useEffect(() => {
    if (!meta || opened.current) return;
    opened.current = true;
    void startCaseA();
  }, [meta, startCaseA]);

  const value = useMemo<BrokerState>(() => ({
    meta, views, steps, hasVolunteerInput, busy, error, run, push, undo, startCaseA, retry, clearError,
    evaluation, loadEvaluation,
  }), [meta, views, steps, hasVolunteerInput, busy, error, run, push, undo, startCaseA, retry, clearError,
    evaluation, loadEvaluation]);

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
