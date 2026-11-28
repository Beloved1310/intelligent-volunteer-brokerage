import { RoutePage } from "@/components/layout/RoutePage";
import { IdeaView } from "@/features/idea/IdeaView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/");

export default function Page() {
  return <RoutePage><IdeaView /></RoutePage>;
}
