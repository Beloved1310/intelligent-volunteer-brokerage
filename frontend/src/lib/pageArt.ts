// Page illustrations and their accessible descriptions. Pages without an entry have no art.
import type { IllustrationScene } from "./scenes";

export interface PageArt { scene: IllustrationScene; alt: string }

const PAGE_ART: Record<string, PageArt> = {
  "/understood": { scene: "heard", alt: "A coordinator reads back a volunteer's interests and preferences so the volunteer can confirm what was understood." },
  "/checked": { scene: "checked", alt: "A volunteer and coordinator check time, delivery mode, distance, and eligibility on a role sheet." },
  "/recommendations": { scene: "matches", alt: "A volunteer and coordinator compare three role cards representing different activities before exploring the best fits." },
  "/coordinator": { scene: "referral", alt: "A volunteer and coordinator review separate questions to ask the organisation and the volunteer before referral." },
  "/change": { scene: "change", alt: "The volunteer and coordinator update the plan: online volunteering is crossed out and an in-person option is marked." },
  "/limits": { scene: "limits", alt: "A coordinator and researcher review a small sample of role records and note questions to answer before a pilot." },
  "/compare": { scene: "compare", alt: "Two matching approaches are compared side by side: keyword search and concept-based matching of different phrases." },
  "/inspect/trace": { scene: "trace", alt: "A coordinator follows the volunteer input, checks, and recommendation through a three-step decision trace." },
  "/inspect/layers": { scene: "layers", alt: "A coordinator reviews separate layers for the volunteer's words, the system's interpretation, and the opportunity record." },
  "/inspect/decisions": { scene: "policy", alt: "Two ranking policies are compared: one prioritises preference fit and the other prioritises confirmed feasibility." },
  "/inspect/tests": { scene: "evaluation", alt: "A coordinator checks example scenarios against their expected outcomes in the designed-behaviour evaluation." },
  "/inspect/models": { scene: "models", alt: "Two methods suggest volunteer roles, and a coordinator checks both suggestions against the same requirements." },
};

export const pageArt = (href?: string): PageArt | undefined => (href ? PAGE_ART[href] : undefined);
