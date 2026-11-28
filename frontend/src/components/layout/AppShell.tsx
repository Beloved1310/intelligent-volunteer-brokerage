"use client";
import type { ReactNode } from "react";
import { useBroker } from "@/state/BrokerProvider";
import { JourneyBar } from "./JourneyBar";
import { TopNav } from "./TopNav";

export function AppShell({ children }: { children: ReactNode }) {
  const { error, clearError } = useBroker();
  return (
    <>
      <a className="skip" href="#content">Skip to content</a>
      <TopNav />
      <main id="content" className="page">
        <JourneyBar />
        {error && <div className="error" role="alert">{error} <button className="link" onClick={clearError}>Dismiss</button></div>}
        {children}
      </main>
      <footer className="foot">A TeamKinetic × NTU KTP prototype · fictional data · nothing is saved</footer>
    </>
  );
}
