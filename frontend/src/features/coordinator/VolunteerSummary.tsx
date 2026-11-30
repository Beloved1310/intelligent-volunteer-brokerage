"use client";
import { verifyCredential } from "@/lib/actions";
import type { CoordinatorStep } from "@/lib/types";
import { Card } from "@/components/ui/Card";
import { useBroker } from "@/state/BrokerProvider";

type Needs = CoordinatorStep["output"]["needs"];

/** What the broker understood about the volunteer, as values; never their own words (NFR12).
 *  A credential the volunteer could not confirm can be verified here, and only here (decision 08). */
export function VolunteerSummary({ needs }: { needs: Needs }) {
  const { push, busy } = useBroker();
  return (
    <Card className="volunteer-summary">
      <details>
        <summary>
          <strong>Volunteer summary</strong>
          <span>{needs.hard.length + (needs.preferences.length ? 1 : 0)} details · Show</span>
        </summary>
        <dl className="facts-list">
        {needs.hard.map((r) => (
          <div key={r.field}>
            <dt>{r.label}</dt>
            <dd>
              {r.text}
              {r.credential && r.kind === "missing" && (
                <button type="button" className="btn small" disabled={busy}
                  onClick={() => void push(verifyCredential(r.credential!))}>Record as verified</button>
              )}
            </dd>
          </div>
        ))}
        {needs.preferences.length > 0 && (
          <div><dt>Would like</dt><dd>{needs.preferences.map((p) => p.label).join(", ")}</dd></div>
        )}
        </dl>
      </details>
    </Card>
  );
}
