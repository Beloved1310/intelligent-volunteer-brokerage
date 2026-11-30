import { RoutePage } from "@/components/layout/RoutePage";
import { CompareView } from "@/features/compare/CompareView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/compare");

export default function Page() {
  return (
    <RoutePage title="Broker and keyword search" caption="Compare both methods on the same request and roles.">
      <CompareView />
    </RoutePage>
  );
}
