"use client";
import { LogoMark } from "@/components/ui/LogoMark";
import { useBroker } from "@/state/BrokerProvider";

/** Show the product summary and optional prototype details. */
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
      <div className="footer-bottom">
        <span>A prototype for TeamKinetic and NTU KTP</span>
        <a href="#content">Back to top</a>
      </div>
    </footer>
  );
}
