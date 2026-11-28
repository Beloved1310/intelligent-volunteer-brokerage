import { RoutePage } from "@/components/layout/RoutePage";
import { ChangeView } from "@/features/change/ChangeView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/change");

export default function Page() {
  return <RoutePage run><ChangeView /></RoutePage>;
}
