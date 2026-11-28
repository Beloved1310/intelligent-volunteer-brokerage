"use client";
import { usePathname } from "next/navigation";
import { STORY, groupFor, routeFor, storyStep } from "@/lib/routes";
import { useBroker } from "@/state/BrokerProvider";
import { pageArt } from "@/lib/pageArt";
import { CommunityIllustration } from "@/components/ui/CommunityIllustration";

/** Title, one-line caption, and where this page sits in the story. */
export function PageHeader({ title, caption }: { title?: string; caption?: string }) {
  const path = usePathname();
  const route = routeFor(path);
  const step = storyStep(path);
  const section = useBroker().meta?.guide.sections.find((s) => s.id === route?.section);
  const text = caption ?? section?.caption;
  const art = pageArt(route?.href);
  return (
    <header className={art ? "page-header with-art" : "page-header"}>
      <div className="page-heading-copy">
        {step ? (
          <div className="progress" aria-label={`Step ${step} of ${STORY.length}`}>
            <span className="eyebrow">Step {step} of {STORY.length}</span>
            <span className="bar"><span style={{ width: `${(step / STORY.length) * 100}%` }} /></span>
          </div>
        ) : <span className="eyebrow">{groupFor(path) ?? "Behind the scenes"}</span>}
        <h1>{title ?? section?.title ?? route?.label}</h1>
        {text && <p className="caption">{text}</p>}
      </div>
      {art && <figure className="page-art"><CommunityIllustration scene={art.scene} alt={art.alt} /><figcaption>{art.caption}</figcaption></figure>}
    </header>
  );
}
