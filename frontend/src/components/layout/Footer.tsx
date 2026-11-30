"use client";
import { DownloadMark, GitHubMark } from "@/components/ui/icons";
import { LogoMark } from "@/components/ui/LogoMark";
import { useBroker } from "@/state/BrokerProvider";

const REPOSITORY = "https://github.com/Beloved1310/intelligent-volunteer-brokerage";
// The submitted prototype note, served from frontend/public.
const NOTE = "/ktp-note-adefisayo-adejumo.pdf";

/** Show the product summary, optional prototype details and a link to the code. */
export function Footer() {
  // Read the count from the loaded catalogue.
  const opportunities = useBroker().meta?.facts.opportunities;
  return (
    <footer className="footer">
      <div className="footer-inner">
        <div className="footer-identity">
          <span className="footer-mark"><LogoMark size={23} accent /></span>
          <div>
            <p className="footer-name">Volunteer Broker</p>
            <p className="footer-tagline">Find suitable roles. Check the details. People decide.</p>
          </div>
        </div>
        <div className="footer-actions">
          <a className="footer-code" href={NOTE} download>
            <DownloadMark /> Download the note (PDF)
          </a>
          <a className="footer-code" href={REPOSITORY} target="_blank" rel="noopener noreferrer">
            <GitHubMark /> View the code
          </a>
          <details className="footer-about">
            <summary>About this prototype</summary>
            <div className="footer-popover">
              <ul>
                <li>
                  {opportunities !== undefined ? `${opportunities} fictional` : "Fictional"}{" "}
                  opportunities and two sample cases
                </li>
                <li>No live TeamKinetic connection</li>
                <li>Nothing is saved</li>
              </ul>
            </div>
          </details>
        </div>
      </div>
      <div className="footer-bottom">
        <span>A prototype for TeamKinetic and NTU KTP</span>
        <a href="#content">Back to top</a>
      </div>
    </footer>
  );
}
