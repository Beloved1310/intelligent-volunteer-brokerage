// The only module that talks to the network. Every call goes to the Python
// BrokerageService through app.py; nothing is computed here.
import type { Action, Evaluation, Meta, Views } from "./types";

async function request<T>(path: string, body?: unknown): Promise<T> {
  const init: RequestInit = body === undefined
    ? { cache: "no-store" }
    : { method: "POST", cache: "no-store", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const res = await fetch(path, init);
  const json = await res.json().catch(() => ({ error: res.statusText }));
  if (!res.ok) throw new Error((json as { error?: string }).error || res.statusText);
  return json as T;
}

export const getMeta = () => request<Meta>("/api/meta");

export const getEvaluation = () => request<Evaluation>("/api/evaluation");

/** Replay the whole journey; the server returns each audience's payload shaped separately. */
export const runJourney = (steps: Action[], policy: string) =>
  request<Views>("/api/run", { steps, policy, audiences: ["panel"] });
