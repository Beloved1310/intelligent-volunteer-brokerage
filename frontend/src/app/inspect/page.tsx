import Link from "next/link";
import { NAV } from "@/lib/routes";

export const metadata = { title: "Behind the scenes" };

export default function Page() {
  const tools = NAV.find((g) => g.title === "Behind the scenes")?.routes ?? [];
  return (
    <>
      <header className="page-header"><h1>Behind the scenes</h1></header>
      <article className="sec"><ul>{tools.map((r) => <li key={r.href}><Link href={r.href}>{r.label}</Link></li>)}</ul></article>
    </>
  );
}
