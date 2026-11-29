import { RoutePage } from "@/components/layout/RoutePage";
import { MatchJourney } from "@/features/journey/MatchJourney";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/match");

export default function Page() {
  return (
    <RoutePage title="From request to match" caption="Each button shows the next step, worked out from the same request.">
      <MatchJourney />
    </RoutePage>
  );
}
