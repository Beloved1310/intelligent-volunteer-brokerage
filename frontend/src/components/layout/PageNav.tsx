"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { neighbours } from "@/lib/routes";

export function PageNav() {
  const { prev, next } = neighbours(usePathname());
  return (
    <nav className="page-nav" aria-label="Page navigation">
      {prev ? <Link href={prev.href} className="btn ghost">Previous: {prev.label}</Link> : <span />}
      {next && <Link href={next.href} className="btn primary">Next: {next.label}</Link>}
    </nav>
  );
}
