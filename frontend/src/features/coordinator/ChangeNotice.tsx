// One line above the coordinator's review saying the request changed (decision 08). The list below
// shows the effect, with "was #1" tags. The engine writes every word. This only lays it out.
import type { CoordinatorUpdate } from "@/lib/types";

export function ChangeNotice({ update }: { update: CoordinatorUpdate }) {
  return (
    <p className="callout warn change-notice" role="status">
      <strong>{update.headline}</strong> {update.what_changed.join(" ")}
    </p>
  );
}
