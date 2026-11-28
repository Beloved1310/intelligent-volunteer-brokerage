import { RoutePage } from "@/components/layout/RoutePage";
import { TraceView } from "@/features/inspect/TraceView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/inspect/trace");

export default function Page() {
  return <RoutePage run title="How it decided" caption="Every step of the latest run."><TraceView /></RoutePage>;
}
