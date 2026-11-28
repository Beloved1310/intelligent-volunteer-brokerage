import type { Heard } from "@/lib/types";
import { Card } from "@/components/ui/Card";

/** What the broker understood about the volunteer, as values. Their own words stay out of the
 *  coordinator's view, as in the coordinator API audience (NFR12). */
export function VolunteerSummary({ heard }: { heard: Heard }) {
  return (
    <Card title="The volunteer" note="What the broker understood">
      <dl className="facts-list">
        {heard.requirements.map((r) => (
          <div key={r.id}><dt>{r.label}</dt><dd>{r.value}</dd></div>
        ))}
        {heard.preferences.length > 0 && (
          <div><dt>Would like</dt><dd>{heard.preferences.map((p) => p.value).join(", ")}</dd></div>
        )}
      </dl>
    </Card>
  );
}
