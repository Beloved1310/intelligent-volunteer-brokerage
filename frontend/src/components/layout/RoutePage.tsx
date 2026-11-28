import type { ReactNode } from "react";
import { PageHeader } from "./PageHeader";
import { PageNav } from "./PageNav";
import { Ready } from "./Ready";

/** The frame every route uses: heading, the page's content once its data has arrived, then previous/next. */
export function RoutePage({ children, run = false, title, caption }: { children: ReactNode; run?: boolean; title?: string; caption?: string }) {
  return (
    <>
      <PageHeader title={title} caption={caption} />
      <Ready run={run}>{children}</Ready>
      <PageNav />
    </>
  );
}
