// Network calls go through app.py to BrokerageService; no matching happens here.
import type { Action, Evaluation, HeldoutComparison, Meta, Views } from "./types";

/** Maximum time to wait for an engine response. */
const TIMEOUT_MS = 20_000;

/** A failed call, with a message fit to show the person using the page. */
export class ApiError extends Error {
  constructor(message: string, readonly status?: number) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, body?: unknown): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  const init: RequestInit = {
    cache: "no-store",
    signal: controller.signal,
    ...(body === undefined
      ? {}
      : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }),
  };
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch (e) {
    throw new ApiError(controller.signal.aborted
      ? "The broker took too long to answer. Try again."
      : "Could not reach the broker. Is `python app.py` running?");
  } finally {
    clearTimeout(timer);
  }
  const json: unknown = await res.json().catch(() => null);
  if (!res.ok) {
    // The engine always answers with { error }. Anything else came from in front of it (a missing
    // or crashed function, a proxy), so say so and give the status, which tells those apart.
    const message = (json as { error?: string } | null)?.error
      || `The broker's API did not answer (HTTP ${res.status}${res.statusText ? ` ${res.statusText}` : ""}).`;
    throw new ApiError(message, res.status);
  }
  if (json === null) throw new ApiError("The broker sent an empty or unreadable answer.", res.status);
  return json as T;
}

/** The payload shape this page was built for; must equal API_VERSION in brokerage/service.py. */
export const API_VERSION = 4;

/** Load the reference data, and refuse a server whose payloads don't match this page. */
export async function getMeta(): Promise<Meta> {
  const meta = await request<Meta>("/api/meta");
  if (meta.api_version !== API_VERSION) {
    const which = (meta.api_version ?? 0) < API_VERSION ? "older" : "newer";
    throw new ApiError(`The broker server is running ${which} code than this page. ` +
      "Restart it (stop `python app.py` and start it again), then reload.");
  }
  return meta;
}

export const getEvaluation = () => request<Evaluation>("/api/evaluation");

/** Concept map versus a language model on held-out text (decision 01). Static: computed from stored vectors. */
export const getHeldout = () => request<HeldoutComparison>("/api/heldout");

/** Replay the whole journey once; the server shapes each audience's payload separately, and each
 *  screen reads only its own: the volunteer's, the coordinator's, or the panel's (decision 08). */
export const runJourney = (steps: Action[], policy: string) =>
  request<Views>("/api/run", { steps, policy, audiences: ["volunteer", "coordinator", "panel"] });
