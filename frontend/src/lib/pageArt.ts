// Page illustrations, accessible descriptions and captions. Pages without an entry have no art.
import type { IllustrationScene } from "./scenes";

export interface PageArt { scene: IllustrationScene; alt: string; caption: string }

const PAGE_ART: Record<string, PageArt> = {
  "/understood": { scene: "heard", alt: "A coordinator reads back a volunteer's interests and preferences so the volunteer can confirm what was understood.", caption: "Review what the broker heard" },
  "/checked": { scene: "checked", alt: "A volunteer and coordinator check time, delivery mode, distance, and eligibility on a role sheet.", caption: "Check the four practical details" },
  "/recommendations": { scene: "matches", alt: "A volunteer and coordinator compare three role cards representing different activities before exploring the best fits.", caption: "Compare opportunities together" },
  "/coordinator": { scene: "referral", alt: "A volunteer and coordinator review separate questions to ask the organisation and the volunteer before referral.", caption: "Agree what to check before referral" },
  "/change": { scene: "change", alt: "The volunteer and coordinator update the plan: online volunteering is crossed out and an in-person option is marked.", caption: "Update the match when circumstances change" },
  "/limits": { scene: "limits", alt: "A coordinator and researcher review a small sample of role records and note questions to answer before a pilot.", caption: "Review the prototype's limits before a pilot" },
  "/compare": { scene: "compare", alt: "Two matching approaches are compared side by side: keyword search and concept-based matching of different phrases.", caption: "Compare keyword search with the broker" },
  "/inspect/trace": { scene: "trace", alt: "A coordinator follows the volunteer input, checks, and recommendation through a three-step decision trace.", caption: "Follow how the decision was reached" },
  "/inspect/layers": { scene: "layers", alt: "A coordinator reviews separate layers for the volunteer's words, the system's interpretation, and the opportunity record.", caption: "Keep words, interpretations, and records separate" },
  "/inspect/decisions": { scene: "policy", alt: "Two ranking policies are compared: one prioritises preference fit and the other prioritises confirmed feasibility.", caption: "Review the matching and ranking rules" },
  "/inspect/tests": { scene: "evaluation", alt: "A coordinator checks example scenarios against their expected outcomes in the designed-behaviour evaluation.", caption: "Check designed behaviours against examples" },
  "/inspect/models": { scene: "models", alt: "Two methods suggest volunteer roles, and a coordinator checks both suggestions against the same requirements.", caption: "Different suggestions, the same checks" },
};

export const pageArt = (href?: string): PageArt | undefined => (href ? PAGE_ART[href] : undefined);
