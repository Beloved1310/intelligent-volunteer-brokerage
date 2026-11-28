import { RoutePage } from "@/components/layout/RoutePage";
import { LimitsView } from "@/features/limits/LimitsView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/limits");

export default function Page() {
  return <RoutePage><LimitsView /></RoutePage>;
}
