import Link from "next/link";
import { Card } from "./Card";

/** Keeps the person's original request visible beside the system's interpretation. */
export function RequestSummary({ statement, understood, checks }: {
  statement: string;
  understood: number;
  checks: number;
}) {
  return (
    <Card className="request-summary">
      <div className="request-summary-head">
        <h2>Your request</h2>
        <Link className="link" href="/input">Edit request</Link>
      </div>
      <blockquote className="request-summary-quote">“{statement}”</blockquote>
      <p className="request-summary-note">
        I found {understood} details in your request.{" "}
        {checks ? `${checks} ${checks === 1 ? "needs" : "need"} checking.` : "No details need checking."}
      </p>
    </Card>
  );
}
