import { RoutePage } from "@/components/layout/RoutePage";
import { TestsView } from "@/features/inspect/TestsView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/inspect/tests");

export default function Page() {
  return <RoutePage title="Tests" caption="Eight checks that the logic behaves as designed. Not proof it works in real life."><TestsView /></RoutePage>;
}
