import type { ReactNode } from "react";
import { PageHeader } from "./PageHeader";
import { PageNav } from "./PageNav";
import { Ready } from "./Ready";

/** Shared page frame with heading and journey navigation. */
export function RoutePage({ children, run = false, title, caption }: { children: ReactNode; run?: boolean; title?: string; caption?: string }) {
  return (
    <>
      <PageHeader title={title} caption={caption} />
      <Ready run={run}>{children}</Ready>
      <PageNav />
    </>
  );
}
