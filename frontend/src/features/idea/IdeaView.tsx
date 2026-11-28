"use client";
import Link from "next/link";
import { useMeta } from "@/state/BrokerProvider";

export function IdeaView() {
  const { idea } = useMeta().guide;
  return (
    <div className="hero hero-layout">
      <div className="hero-copy">
        <span className="hero-kicker"><span aria-hidden="true">✦</span> A more thoughtful way to match</span>
        <p className="hero-lead">{idea.personal}</p>
        <blockquote className="principle">{idea.principle}</blockquote>
        <p>{idea.two_sides}</p>
        <p className="hint">{idea.caveat}</p>
        <Link className="btn primary large" href="/input">Meet the volunteer <span aria-hidden="true">→</span></Link>
      </div>
      <figure className="hero-art">
        <img src="/images/community-connection.svg" alt="A volunteer helping a neighbour learn to use a laptop at a community table." />
        <figcaption><span className="art-dot" aria-hidden="true" /> Making the right connection, together</figcaption>
      </figure>
    </div>
  );
}
