// The navigation model: one list drives the top bar, the previous/next links and
// each page's <title>. The story follows the brief's order (D-65); the panel's
// inspection tools sit in their own "Behind the scenes" menu (D-72, D-73).
import type { Metadata } from "next";

export interface RouteDef {
  href: string;
  label: string;
  /** Section id in data/demo_guide.json, for the page's title and caption. */
  section?: string;
  /** Pages that only need /api/meta render before the first run finishes. */
  needsRun: boolean;
}

export interface RouteGroup { title: string; routes: RouteDef[] }

export const NAV: RouteGroup[] = [
  {
    title: "The story",
    routes: [
      { href: "/", label: "The idea", section: "idea", needsRun: false },
      { href: "/input", label: "Tell us", section: "input", needsRun: false },
      { href: "/understood", label: "Heard", section: "understood", needsRun: true },
      { href: "/checked", label: "Checked", section: "checked", needsRun: true },
      { href: "/recommendations", label: "Matches", section: "recommendations", needsRun: true },
      { href: "/coordinator", label: "Next steps", section: "coordinator", needsRun: true },
      { href: "/change", label: "Life changes", section: "change", needsRun: true },
      { href: "/limits", label: "Limits", section: "limits", needsRun: false },
    ],
  },
  {
    title: "Behind the scenes",
    routes: [
      { href: "/compare", label: "vs keyword search", needsRun: true },
      { href: "/inspect/trace", label: "How it decided", needsRun: true },
      { href: "/inspect/layers", label: "Said, assumed, recorded", needsRun: true },
      { href: "/inspect/decisions", label: "Design rules", needsRun: true },
      { href: "/inspect/tests", label: "Tests", needsRun: false },
    ],
  },
];

export const ROUTES: RouteDef[] = NAV.flatMap((g) => g.routes);
export const STORY = NAV[0].routes;
export const BEHIND = NAV[1].routes;

const normalise = (path: string) => (path.length > 1 ? path.replace(/\/+$/, "") : path);

export const routeFor = (path: string) => ROUTES.find((r) => r.href === normalise(path));

export function neighbours(path: string): { prev?: RouteDef; next?: RouteDef } {
  const i = ROUTES.findIndex((r) => r.href === normalise(path));
  return i < 0 ? {} : { prev: ROUTES[i - 1], next: ROUTES[i + 1] };
}

/** Position in the story (1-based), or undefined for "Behind the scenes" pages. */
export function storyStep(path: string): number | undefined {
  const i = STORY.findIndex((r) => r.href === normalise(path));
  return i < 0 ? undefined : i + 1;
}

export const pageMetadata = (href: string): Metadata => ({ title: routeFor(href)?.label });
