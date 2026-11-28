"use client";
import type { ReactNode } from "react";
import type { Heard } from "@/lib/types";
import { AvailabilityControl, ClearanceControl, DistanceControl, ModeControl } from "./controls";
import { HeardRowView } from "./HeardRowView";

/** Requirement controls keyed by the row's stable id. */
const CONTROLS: Record<string, (raw: Heard["raw"]) => ReactNode> = {
  availability: (raw) => <AvailabilityControl raw={raw} />,
  mode: (raw) => <ModeControl raw={raw} />,
  distance: (raw) => <DistanceControl raw={raw} />,
  eligibility: (raw) => <ClearanceControl raw={raw} />,
};

export function RequirementsTable({ heard }: { heard: Heard }) {
  return (
    <ul className="heard-list">
      {heard.requirements.map((r) => <HeardRowView key={r.id} row={r} control={CONTROLS[r.id]?.(heard.raw)} />)}
    </ul>
  );
}
