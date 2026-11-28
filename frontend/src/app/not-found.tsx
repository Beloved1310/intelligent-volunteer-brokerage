import Link from "next/link";

export default function NotFound() {
  return (
    <article className="sec">
      <h1>Page not found</h1>
      <p><Link href="/">Back to the start</Link></p>
    </article>
  );
}
