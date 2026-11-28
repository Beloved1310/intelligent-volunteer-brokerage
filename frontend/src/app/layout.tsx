import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Plus_Jakarta_Sans } from "next/font/google";
import { AppShell } from "@/components/layout/AppShell";
import { BrokerProvider } from "@/state/BrokerProvider";
import "./globals.css";

// Self-hosted at build time, so the built app needs no font request at runtime.
const sans = Plus_Jakarta_Sans({ subsets: ["latin"], weight: ["400", "500", "600", "700", "800"], variable: "--font-sans", display: "swap" });

export const metadata: Metadata = {
  title: { template: "%s · Volunteer Broker", default: "Volunteer Broker" },
  description: "A TeamKinetic × NTU KTP prototype: an intelligent volunteer broker.",
  icons: { icon: "/icon.svg" },
};

export const viewport: Viewport = {
  width: "device-width", initialScale: 1,
  themeColor: [{ media: "(prefers-color-scheme: light)", color: "#0f6e66" }, { media: "(prefers-color-scheme: dark)", color: "#0d1715" }],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={sans.variable}>
      <body>
        <BrokerProvider>
          <AppShell>{children}</AppShell>
        </BrokerProvider>
      </body>
    </html>
  );
}
