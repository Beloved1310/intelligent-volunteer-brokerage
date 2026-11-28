import { RoutePage } from "@/components/layout/RoutePage";
import { RecommendationsView } from "@/features/recommendations/RecommendationsView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/recommendations");

export default function Page() {
  return <RoutePage run><RecommendationsView /></RoutePage>;
}
