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

/** The home page: the dashboard. It opens on why the prototype exists and links to every area. */
export const HOME: RouteDef = { href: "/", label: "Dashboard", section: "idea", needsRun: false };

export const NAV: RouteGroup[] = [
  {
    // The volunteer's journey: the request, then one page where each button shows the next step (decision 09).
    title: "Journey",
    routes: [
      { href: "/input", label: "Volunteer request", section: "input", needsRun: false },
      { href: "/match", label: "From request to match", needsRun: true },
    ],
  },
  {
    // The coordinator's side of the broker (decision 08). One page, so the top bar shows it as a plain link.
    title: "For coordinators",
    routes: [
      { href: "/coordinator", label: "For coordinators", section: "coordinator", needsRun: true },
    ],
  },
  {
    // How it works, and what it cannot do yet. Limits comes last: the tour ends on what is not proven.
    title: "Behind the scenes",
    routes: [
      { href: "/compare", label: "Compare with keyword search", needsRun: true },
      { href: "/inspect/trace", label: "How the broker decided", needsRun: true },
      { href: "/inspect/layers", label: "Evidence sources", needsRun: true },
      { href: "/inspect/decisions", label: "Design rules", needsRun: true },
      { href: "/inspect/tests", label: "Tests", needsRun: false },
      { href: "/inspect/models", label: "Model comparison", needsRun: false },
      { href: "/limits", label: "Limits", section: "limits", needsRun: false },
    ],
  },
];

export const ROUTES: RouteDef[] = [HOME, ...NAV.flatMap((g) => g.routes)];
const group = (title: string) => NAV.find((g) => g.title === title)?.routes ?? [];
export const STORY = group("Journey");
export const COORDINATOR = group("For coordinators");
export const BEHIND = group("Behind the scenes");

const normalise = (path: string) => (path.length > 1 ? path.replace(/\/+$/, "") : path);

export const routeFor = (path: string) => ROUTES.find((r) => r.href === normalise(path));

/** The order Previous and Next walk through: the dashboard, the volunteer's journey, the coordinator,
 *  then behind the scenes, ending on the limits. Kept apart from the menus, which group by audience. */
export const TOUR: RouteDef[] = [HOME, ...STORY, ...COORDINATOR, ...BEHIND];

export function neighbours(path: string): { prev?: RouteDef; next?: RouteDef } {
  const i = TOUR.findIndex((r) => r.href === normalise(path));
  return i < 0 ? {} : { prev: TOUR[i - 1], next: TOUR[i + 1] };
}

/** The heading a page sits under: "Journey", "For coordinators" or "Behind the scenes"; the home page is the dashboard. */
export const groupFor = (path: string) =>
  normalise(path) === HOME.href ? HOME.label : NAV.find((g) => g.routes.some((r) => r.href === normalise(path)))?.title;

export const pageMetadata = (href: string): Metadata => ({ title: routeFor(href)?.label });
