"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { NAV, routeFor, type RouteDef } from "@/lib/routes";
import { LogoMark } from "@/components/ui/LogoMark";
import { useBroker } from "@/state/BrokerProvider";
import { DropdownMenu } from "./DropdownMenu";

/** A page that shows a run's results is marked while no request has been sent (D-91). */
function NavLink({ route, active, step }: { route: RouteDef; active?: string; step?: number }) {
  const waiting = route.needsRun && !useBroker().views?.panel.steps.length;
  return (
    <li>
      <Link href={route.href} aria-current={route.href === active ? "page" : undefined}
        className={waiting ? "waiting" : undefined}>
        {step !== undefined && <span className="nav-step" aria-hidden="true">{step}</span>}
        {route.label}
        {waiting && <span className="nav-wait">after the request</span>}
      </Link>
    </li>
  );
}

/** Main navigation, one entry per audience: the volunteer's journey, coordinators, the people
 *  the prototype is shown to, and the inspection pages (D-89). */
export function TopNav() {
  const path = usePathname();
  const active = routeFor(path)?.href;
  const [menuOpen, setMenuOpen] = useState(false);   // the small-screen menu
  useEffect(() => setMenuOpen(false), [path]);

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <Link href="/" className="logo">
          <span className="logo-mark"><LogoMark /></span>
          Volunteer Broker
        </Link>
        <button type="button" className="menu-toggle" aria-expanded={menuOpen} aria-controls="main-nav"
          onClick={() => setMenuOpen((o) => !o)}>
          {menuOpen ? "Close" : "Menu"}
        </button>
        <nav id="main-nav" className={`main-nav ${menuOpen ? "open" : ""}`} aria-label="Main">
          <ul>
            {NAV.map((g) => g.routes.length === 1
              ? <NavLink key={g.title} route={g.routes[0]} active={active} />
              : (
                <DropdownMenu key={g.title} label={g.title} className={g.title === "Journey" ? "journey-menu" : ""}
                  active={g.routes.some((r) => r.href === active)}>
                  {g.routes.map((r, i) => (
                    <NavLink key={r.href} route={r} active={active} step={g.title === "Journey" ? i + 1 : undefined} />
                  ))}
                </DropdownMenu>
              ))}
          </ul>
        </nav>
      </div>
    </header>
  );
}
