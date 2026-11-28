import { RoutePage } from "@/components/layout/RoutePage";
import { TraceView } from "@/features/inspect/TraceView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/inspect/trace");

export default function Page() {
  return <RoutePage run title="How the broker decided" caption="See each step of the latest run."><TraceView /></RoutePage>;
}
