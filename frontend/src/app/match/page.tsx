import { RoutePage } from "@/components/layout/RoutePage";
import { MatchJourney } from "@/features/journey/MatchJourney";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/match");

// The journey brings its own step heading and Back/Next, so the frame adds neither.
export default function Page() {
  return <RoutePage bare><MatchJourney /></RoutePage>;
}
