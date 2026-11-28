import Link from "next/link";
import { BEHIND } from "@/lib/routes";
import { CommunityIllustration } from "@/components/ui/CommunityIllustration";

export const metadata = { title: "Behind the scenes" };

export default function Page() {
  return (
    <>
      <header className="page-header with-art">
        <div className="page-heading-copy">
          <span className="eyebrow">More detail</span>
          <h1>Behind the scenes</h1>
          <p className="caption">See how the broker reads a request, checks roles and explains its results.</p>
        </div>
        <figure className="page-art">
          <CommunityIllustration scene="trace" alt="A coordinator follows a volunteer request through matching checks to a recommendation." />
          <figcaption>Follow each decision</figcaption>
        </figure>
      </header>
      <article className="sec"><ul>{BEHIND.map((r) => <li key={r.href}><Link href={r.href}>{r.label}</Link></li>)}</ul></article>
    </>
  );
}
