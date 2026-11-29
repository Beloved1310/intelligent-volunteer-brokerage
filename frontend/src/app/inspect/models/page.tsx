import { RoutePage } from "@/components/layout/RoutePage";
import { ModelsView } from "@/features/models/ModelsView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/inspect/models");

export default function Page() {
  return (
    <RoutePage title="Models suggest, rules decide"
      caption="The concept map and a language model on text neither was built from. Each proposes roles; the same rules decide.">
      <ModelsView />
    </RoutePage>
  );
}
