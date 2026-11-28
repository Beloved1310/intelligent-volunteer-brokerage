// Builders for the journey actions the page sends. They only describe what the
// person did ("set the distance to 2 miles"); the engine decides what that means.
import type { Action } from "./types";

export const describe = (statement: string): Action => ({ action: "describe", statement });

export const correct = (field: string, value: string | number | boolean | null): Action =>
  ({ action: "correct", field, value });

export const setAvailability = (days: string[], periods: string[]): Action =>
  ({ action: "set_availability", days, periods });

export const setMode = (field: "online" | "in_person", value: boolean | null): Action => correct(field, value);

export const setDistance = (miles: number | null): Action => correct("max_distance_miles", miles);

export const setClearance = (value: string): Action =>
  value === "verified"
    ? { action: "verify_credential", credential: "safeguarding_clearance", status: "verified" }
    : correct("credential.safeguarding_clearance", value === "" ? null : value);

export const addPreference = (concept: string): Action => correct(`preference.${concept}`, 1);

export const removePreference = (concept: string): Action => correct(`preference.${concept}`, null);

export const reweightPreference = (concept: string, weight: number): Action => correct(`preference.${concept}`, weight);

export const setPolicy = (policy: string): Action => ({ action: "set_policy", policy });

/** Actions that correct the profile, after which the page shows what the rerun changed. */
export const CORRECTIONS: ReadonlyArray<Action["action"]> = ["correct", "set_availability", "verify_credential"];
