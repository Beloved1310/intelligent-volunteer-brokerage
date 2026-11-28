import { RoutePage } from "@/components/layout/RoutePage";
import { CheckedView } from "@/features/checked/CheckedView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/checked");

export default function Page() {
  return <RoutePage run><CheckedView /></RoutePage>;
}
