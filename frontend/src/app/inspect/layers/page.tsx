import { RoutePage } from "@/components/layout/RoutePage";
import { LayersView } from "@/features/inspect/LayersView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/inspect/layers");

export default function Page() {
  return (
    <RoutePage title="Evidence sources"
      caption="See what the volunteer said, what the broker inferred and what the listing says.">
      <LayersView />
    </RoutePage>
  );
}
