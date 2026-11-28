import { RoutePage } from "@/components/layout/RoutePage";
import { TestsView } from "@/features/inspect/TestsView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/inspect/tests");

export default function Page() {
  return <RoutePage title="Tests" caption="Eight checks of the designed behaviour, run on their own fixed inputs, not your request. They do not prove real-world results."><TestsView /></RoutePage>;
}
