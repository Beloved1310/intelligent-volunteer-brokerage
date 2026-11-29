import type { ReactNode } from "react";
import { PageHeader } from "./PageHeader";
import { PageNav } from "./PageNav";
import { Ready } from "./Ready";

/** Shared page frame: heading, the page once it can render (see <Ready>), then previous/next. */
export function RoutePage({ children, title, caption }: { children: ReactNode; title?: string; caption?: string }) {
  return (
    <>
      <PageHeader title={title} caption={caption} />
      <Ready>{children}</Ready>
      <PageNav />
    </>
  );
}
