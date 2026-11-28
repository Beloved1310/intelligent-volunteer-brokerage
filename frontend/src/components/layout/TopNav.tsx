"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { BEHIND, STORY, routeFor } from "@/lib/routes";

/** A standard top navigation bar: the story's steps, plus a "Behind the scenes" menu. */
export function TopNav() {
  const path = usePathname();
  const active = routeFor(path)?.href;
  const [menuOpen, setMenuOpen] = useState(false);
  const [journeyOpen, setJourneyOpen] = useState(false);
  const [moreOpen, setMoreOpen] = useState(false);
  const journeyRef = useRef<HTMLLIElement>(null);
  const moreRef = useRef<HTMLLIElement>(null);
  const behindActive = BEHIND.some((r) => r.href === active);

  useEffect(() => { setMenuOpen(false); setJourneyOpen(false); setMoreOpen(false); }, [path]);
  useEffect(() => {
    if (!journeyOpen && !moreOpen) return;
    const close = (e: MouseEvent) => {
      if (!journeyRef.current?.contains(e.target as Node)) setJourneyOpen(false);
      if (!moreRef.current?.contains(e.target as Node)) setMoreOpen(false);
    };
    const esc = (e: KeyboardEvent) => {
      if (e.key === "Escape") { setJourneyOpen(false); setMoreOpen(false); }
    };
    document.addEventListener("click", close);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("click", close); document.removeEventListener("keydown", esc); };
  }, [journeyOpen, moreOpen]);

  return (
    <header className="topbar">
      <div className="topbar-inner">
        <Link href="/" className="logo">
          <span className="logo-mark" aria-hidden>
            <svg viewBox="0 0 24 24" width="18" height="18"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" fill="currentColor" /></svg>
          </span>
          Volunteer Broker
        </Link>
        <button className="menu-toggle" aria-expanded={menuOpen} aria-controls="main-nav" onClick={() => { setMenuOpen((o) => !o); setJourneyOpen(false); setMoreOpen(false); }}>
          {menuOpen ? "Close" : "Menu"}
        </button>
        <nav id="main-nav" className={`main-nav ${menuOpen ? "open" : ""}`} aria-label="Main">
          <ul>
            <li ref={journeyRef} className="more">
              <button className={`more-toggle ${STORY.some((r) => r.href === active) ? "active" : ""}`} aria-expanded={journeyOpen} aria-haspopup="true" onClick={() => { setJourneyOpen((o) => !o); setMoreOpen(false); }}>
                Journey <span aria-hidden>▾</span>
              </button>
              {journeyOpen && (
                <ul className="more-menu journey-menu">
                  {STORY.map((r, i) => (
                    <li key={r.href}>
                      <Link href={r.href} aria-current={r.href === active ? "page" : undefined}>
                        <span className="nav-step" aria-hidden="true">{i + 1}</span>{r.label}
                      </Link>
                    </li>
                  ))}
                </ul>
              )}
            </li>
            <li ref={moreRef} className="more">
              <button className={`more-toggle ${behindActive ? "active" : ""}`} aria-expanded={moreOpen} aria-haspopup="true" onClick={() => { setMoreOpen((o) => !o); setJourneyOpen(false); }}>
                Behind the scenes <span aria-hidden>▾</span>
              </button>
              {moreOpen && (
                <ul className="more-menu">
                  {BEHIND.map((r) => (
                    <li key={r.href}><Link href={r.href} aria-current={r.href === active ? "page" : undefined}>{r.label}</Link></li>
                  ))}
                </ul>
              )}
            </li>
          </ul>
        </nav>
      </div>
    </header>
  );
}
