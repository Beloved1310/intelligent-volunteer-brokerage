import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Commissioner } from "next/font/google";
import { AppShell } from "@/components/layout/AppShell";
import { BrokerProvider } from "@/state/BrokerProvider";
import "./globals.css";

// Download the font at build time; the app makes no font request at runtime.
const commissioner = Commissioner({ subsets: ["latin"], variable: "--font-sans", display: "swap" });

export const metadata: Metadata = {
  title: { template: "%s | Volunteer Broker", default: "Volunteer Broker" },
  description: "A prototype that helps match volunteers with community roles.",
  icons: { icon: "/icon.svg" },
};

export const viewport: Viewport = {
  width: "device-width", initialScale: 1,
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#0f6e66" },
    { media: "(prefers-color-scheme: dark)", color: "#0d1715" },
  ],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={commissioner.variable}>
      {/* Browser extensions (Grammarly, ColorZilla, …) add attributes to <body> before React loads.
          This ignores attribute differences on <body> only; mismatches inside the app still warn. */}
      <body suppressHydrationWarning>
        <BrokerProvider>
          <AppShell>{children}</AppShell>
        </BrokerProvider>
      </body>
    </html>
  );
}
