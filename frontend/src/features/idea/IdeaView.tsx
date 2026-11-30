"use client";
import Link from "next/link";
import { useMeta } from "@/state/BrokerProvider";
import { CommunityIllustration } from "@/components/ui/CommunityIllustration";

/** Where each area of the prototype starts, and what it shows, in one line each. */
const AREAS = [
  { href: "/input", title: "Volunteer journey",
    text: "Send a request, then press each button to see what the broker does with it." },
  { href: "/coordinator", title: "For coordinators",
    text: "Every role, what to confirm, and who to ask before referral." },
  { href: "/compare", title: "Behind the scenes",
    text: "A comparison with keyword search, where each fact came from, the tests, and AI." },
  { href: "/limits", title: "Limits", text: "What this prototype cannot do yet, and what to learn before a pilot." },
];

/** The dashboard: why the prototype exists, then a way into each area. */
export function IdeaView() {
  const { idea } = useMeta().guide;
  return (
    <>
      <div className="hero hero-layout">
        <div className="hero-copy">
          <p className="hero-lead">{idea.personal}</p>
          <blockquote className="principle">{idea.principle}</blockquote>
          <p>{idea.two_sides}</p>
          <p className="hint">{idea.caveat}</p>
          <Link className="btn primary large" href="/input">Start with Case A</Link>
        </div>
        <figure className="hero-art">
          <CommunityIllustration scene="idea"
            alt={"A volunteer and coordinator talk about the volunteer's technology and teaching interests "
              + "while looking through opportunities on a laptop."} />
        </figure>
      </div>
      <nav className="dashboard" aria-label="Areas of the prototype">
        {AREAS.map((a) => (
          <Link key={a.href} href={a.href} className="dashboard-tile">
            <strong>{a.title}</strong>
            <span>{a.text}</span>
          </Link>
        ))}
      </nav>
    </>
  );
}
