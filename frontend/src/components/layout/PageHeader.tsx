"use client";
import { usePathname } from "next/navigation";
import { STORY, routeFor, storyStep } from "@/lib/routes";
import { useBroker } from "@/state/BrokerProvider";

const PAGE_ART: Record<string, { src: string; alt: string; caption: string }> = {
  "/understood": { src: "/images/listening-together.svg", alt: "A volunteer and coordinator listening to one another over tea.", caption: "Listen before matching" },
  "/checked": { src: "/images/checking-together.svg", alt: "A volunteer and coordinator reviewing a role's practical details together.", caption: "Check the details together" },
  "/recommendations": { src: "/images/community-activity.svg", alt: "Neighbours working together in a community garden.", caption: "Find a place to contribute" },
  "/coordinator": { src: "/images/making-a-plan.svg", alt: "A volunteer and coordinator making a plan together at a table.", caption: "A conversation comes next" },
  "/change": { src: "/images/adapting-plans.svg", alt: "A volunteer and coordinator adapting a plan as circumstances change.", caption: "Life can change the plan" },
  "/limits": { src: "/images/reflecting-together.svg", alt: "Two community partners reflecting on ideas and questions together.", caption: "Keep people in the picture" },
};

/** Title, one-line caption, and where this page sits in the story. */
export function PageHeader({ title, caption }: { title?: string; caption?: string }) {
  const path = usePathname();
  const route = routeFor(path);
  const step = storyStep(path);
  const section = useBroker().meta?.guide.sections.find((s) => s.id === route?.section);
  const text = caption ?? section?.caption;
  const art = PAGE_ART[route?.href ?? ""];
  return (
    <header className={`page-header ${art ? "with-art" : ""}`}>
      <div className="page-heading-copy">
        {step ? (
          <div className="progress" aria-label={`Step ${step} of ${STORY.length}`}>
            <span className="eyebrow">Step {step} of {STORY.length}</span>
            <span className="bar"><span style={{ width: `${(step / STORY.length) * 100}%` }} /></span>
          </div>
        ) : <span className="eyebrow">Behind the scenes</span>}
        <h1>{title ?? section?.title ?? route?.label}</h1>
        {text && <p className="caption">{text}</p>}
      </div>
      {art && <figure className="page-art"><img src={art.src} alt={art.alt} /><figcaption>{art.caption}</figcaption></figure>}
    </header>
  );
}
