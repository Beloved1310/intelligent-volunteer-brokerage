import { RoutePage } from "@/components/layout/RoutePage";
import { UnderstoodView } from "@/features/understood/UnderstoodView";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/understood");

export default function Page() {
  return <RoutePage run><UnderstoodView /></RoutePage>;
}
