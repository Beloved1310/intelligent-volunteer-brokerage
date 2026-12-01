import type { ReactNode } from "react";
import { PageHeader } from "./PageHeader";
import { PageNav } from "./PageNav";
import { Ready } from "./Ready";

/** Shared page frame: heading, the page once it can render (see <Ready>), then previous/next.
 *  A `bare` page brings its own heading and step controls, so the frame adds neither. */
export function RoutePage({ children, title, caption, bare = false, hideNavigation = false }:
  { children: ReactNode; title?: string; caption?: string; bare?: boolean; hideNavigation?: boolean }) {
  return (
    <>
      {!bare && <PageHeader title={title} caption={caption} />}
      <Ready>{children}</Ready>
      {!bare && !hideNavigation && <PageNav />}
    </>
  );
}
