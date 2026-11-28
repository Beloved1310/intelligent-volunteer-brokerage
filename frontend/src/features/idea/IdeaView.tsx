"use client";
import Link from "next/link";
import { useMeta } from "@/state/BrokerProvider";
import { CommunityIllustration } from "@/components/ui/CommunityIllustration";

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
        <CommunityIllustration scene="idea" alt="A volunteer and coordinator talk about the volunteer's technology and teaching interests while looking through opportunities on a laptop." />
        <figcaption><span className="art-dot" aria-hidden="true" /> From volunteer needs to role opportunities</figcaption>
      </figure>
    </div>
  );
}
