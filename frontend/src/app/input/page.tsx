import { RoutePage } from "@/components/layout/RoutePage";
import { StatementForm } from "@/features/input/StatementForm";
import { pageMetadata } from "@/lib/routes";

export const metadata = pageMetadata("/input");

export default function Page() {
  return <RoutePage><StatementForm /></RoutePage>;
}
