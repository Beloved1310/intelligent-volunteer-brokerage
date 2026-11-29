// Build journey actions. The server interprets them and reruns the engine.
import type { Action } from "./types";

export const describe = (statement: string): Action => ({ action: "describe", statement });

export const correct = (field: string, value: string | number | boolean | null): Action =>
  ({ action: "correct", field, value });

export const setAvailability = (days: string[], periods: string[]): Action =>
  ({ action: "set_availability", days, periods });

export const setMode = (field: "online" | "in_person", value: boolean | null): Action => correct(field, value);

export const setDistance = (miles: number | null): Action => correct("max_distance_miles", miles);

/** What the volunteer says about their clearance. Verifying it is the coordinator's action. */
export const setClearance = (value: string): Action =>
  correct("credential.safeguarding_clearance", value === "" ? null : value);

/** A coordinator records a credential as verified (decision 08). */
export const verifyCredential = (credential: string): Action =>
  ({ action: "verify_credential", credential, status: "verified" });

export const addPreference = (concept: string): Action => correct(`preference.${concept}`, 1);

export const removePreference = (concept: string): Action => correct(`preference.${concept}`, null);

export const reweightPreference = (concept: string, weight: number): Action => correct(`preference.${concept}`, weight);

export const setPolicy = (policy: string): Action => ({ action: "set_policy", policy });

/** Actions that correct the profile, after which the page shows what the rerun changed. */
export const CORRECTIONS: ReadonlyArray<Action["action"]> = ["correct", "set_availability", "verify_credential"];
