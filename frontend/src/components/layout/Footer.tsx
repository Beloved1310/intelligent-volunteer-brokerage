"use client";
import { LogoMark } from "@/components/ui/LogoMark";
import { useBroker } from "@/state/BrokerProvider";

const REPOSITORY = "https://github.com/Beloved1310/intelligent-volunteer-brokerage";
// The submitted prototype note, served from frontend/public.
const NOTE = "/ktp-note-adefisayo-adejumo.pdf";

/** The GitHub mark, drawn inline so the footer loads nothing extra. */
function GitHubMark() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" focusable="false">
      <path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z" />
    </svg>
  );
}

/** A download icon: an arrow into a tray, drawn to match the GitHub mark. */
function DownloadMark() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true" focusable="false" fill="none"
      stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M8 2v8M4.5 6.5 8 10l3.5-3.5M2.5 11v2.5h11V11" />
    </svg>
  );
}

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
              <li>{opportunities !== undefined ? `${opportunities} fictional` : "Fictional"} opportunities and two sample cases</li>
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
