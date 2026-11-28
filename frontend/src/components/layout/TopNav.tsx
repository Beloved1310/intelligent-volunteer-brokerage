"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { BEHIND, COORDINATOR, STORY, routeFor, type RouteDef } from "@/lib/routes";
import { LogoMark } from "@/components/ui/LogoMark";
import { DropdownMenu } from "./DropdownMenu";

function NavLink({ route, active, step }: { route: RouteDef; active?: string; step?: number }) {
  return (
    <li>
      <Link href={route.href} aria-current={route.href === active ? "page" : undefined}>
        {step !== undefined && <span className="nav-step" aria-hidden="true">{step}</span>}
        {route.label}
      </Link>
    </li>
  );
}

/** Main navigation: the volunteer's journey, the coordinator's page, and the inspection pages. */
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
            <DropdownMenu label="Journey" className="journey-menu" active={STORY.some((r) => r.href === active)}>
              {STORY.map((r, i) => <NavLink key={r.href} route={r} active={active} step={i + 1} />)}
            </DropdownMenu>
            {COORDINATOR.map((r) => <NavLink key={r.href} route={r} active={active} />)}
            <DropdownMenu label="Behind the scenes" active={BEHIND.some((r) => r.href === active)}>
              {BEHIND.map((r) => <NavLink key={r.href} route={r} active={active} />)}
            </DropdownMenu>
          </ul>
        </nav>
      </div>
    </header>
  );
}
