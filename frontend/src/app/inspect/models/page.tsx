import { RoutePage } from "@/components/layout/RoutePage";
import { ModelsView } from "@/features/models/ModelsView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/inspect/models");

export default function Page() {
  return (
    <RoutePage title="How role suggestions are checked"
      caption="Two methods suggest roles. The same matching rules assess each one.">
      <ModelsView />
    </RoutePage>
  );
}
