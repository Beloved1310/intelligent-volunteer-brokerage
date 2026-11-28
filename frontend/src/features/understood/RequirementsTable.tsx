"use client";
import type { ReactNode } from "react";
import type { Heard } from "@/lib/types";
import { AvailabilityControl, ClearanceControl, DistanceControl, ModeControl } from "./controls";
import { HeardRowView } from "./HeardRowView";

export function RequirementsTable({ heard }: { heard: Heard }) {
  const controls: Record<string, ReactNode> = {
    "Availability": <AvailabilityControl raw={heard.raw} />,
    "Mode": <ModeControl raw={heard.raw} />,
    "Maximum travel": <DistanceControl raw={heard.raw} />,
    "Eligibility": <ClearanceControl raw={heard.raw} />,
  };
  return <ul className="heard-list">{heard.requirements.map((r) => <HeardRowView key={r.label} row={r} control={controls[r.label]} />)}</ul>;
}
