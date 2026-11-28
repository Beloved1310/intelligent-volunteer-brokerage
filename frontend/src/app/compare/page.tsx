import { RoutePage } from "@/components/layout/RoutePage";
import { CompareView } from "@/features/compare/CompareView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/compare");

export default function Page() {
  return <RoutePage run title="Broker vs keyword search" caption="Same words, same roles, two approaches."><CompareView /></RoutePage>;
}
