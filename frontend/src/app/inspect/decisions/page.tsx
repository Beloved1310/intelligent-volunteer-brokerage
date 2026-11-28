import { RoutePage } from "@/components/layout/RoutePage";
import { DecisionsView } from "@/features/inspect/DecisionsView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/inspect/decisions");

export default function Page() {
  return <RoutePage run title="Design rules" caption="See each rule and how it affected this run."><DecisionsView /></RoutePage>;
}
