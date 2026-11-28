// One route list drives navigation, page titles and journey order.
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
    title: "Journey",
    routes: [
      { href: "/", label: "Why it exists", section: "idea", needsRun: false },
      { href: "/input", label: "Volunteer request", section: "input", needsRun: false },
      { href: "/understood", label: "What we heard", section: "understood", needsRun: true },
      { href: "/checked", label: "Role checks", section: "checked", needsRun: true },
      { href: "/recommendations", label: "Matches", section: "recommendations", needsRun: true },
      { href: "/change", label: "When circumstances change", section: "change", needsRun: true },
      { href: "/limits", label: "Limits", section: "limits", needsRun: false },
    ],
  },
  {
    // The coordinator's side of the broker (D-88). One page, so the top bar shows it as a plain link.
    title: "For coordinators",
    routes: [
      { href: "/coordinator", label: "For coordinators", section: "coordinator", needsRun: true },
    ],
  },
  {
    title: "Behind the scenes",
    routes: [
      { href: "/compare", label: "Compare with keyword search", needsRun: true },
      { href: "/inspect/trace", label: "How the broker decided", needsRun: true },
      { href: "/inspect/layers", label: "Evidence sources", needsRun: true },
      { href: "/inspect/decisions", label: "Design rules", needsRun: true },
      { href: "/inspect/tests", label: "Tests", needsRun: false },
    ],
  },
];

export const ROUTES: RouteDef[] = NAV.flatMap((g) => g.routes);
const group = (title: string) => NAV.find((g) => g.title === title)?.routes ?? [];
export const STORY = group("Journey");
export const COORDINATOR = group("For coordinators");
export const BEHIND = group("Behind the scenes");

const normalise = (path: string) => (path.length > 1 ? path.replace(/\/+$/, "") : path);

export const routeFor = (path: string) => ROUTES.find((r) => r.href === normalise(path));

export function neighbours(path: string): { prev?: RouteDef; next?: RouteDef } {
  const i = ROUTES.findIndex((r) => r.href === normalise(path));
  return i < 0 ? {} : { prev: ROUTES[i - 1], next: ROUTES[i + 1] };
}

/** The heading a page sits under: "Journey", "For coordinators" or "Behind the scenes". */
export const groupFor = (path: string) => NAV.find((g) => g.routes.some((r) => r.href === normalise(path)))?.title;

/** Position in the story (1-based), or undefined for pages outside the journey. */
export function storyStep(path: string): number | undefined {
  const i = STORY.findIndex((r) => r.href === normalise(path));
  return i < 0 ? undefined : i + 1;
}

export const pageMetadata = (href: string): Metadata => ({ title: routeFor(href)?.label });
