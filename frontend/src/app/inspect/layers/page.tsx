import { RoutePage } from "@/components/layout/RoutePage";
import { LayersView } from "@/features/inspect/LayersView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/inspect/layers");

export default function Page() {
  return <RoutePage run title="Said, assumed, recorded" caption="What people said, kept apart from what the system worked out."><LayersView /></RoutePage>;
}
