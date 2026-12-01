import { RoutePage } from "@/components/layout/RoutePage";
import { CoordinatorView } from "@/features/coordinator/CoordinatorView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/coordinator");

export default function Page() {
  return <RoutePage hideNavigation><CoordinatorView /></RoutePage>;
}
