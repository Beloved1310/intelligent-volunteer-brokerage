// Two ways to run the interface, one engine.
//  - `npm run dev`: Next serves the pages and forwards /api/* to the Python service
//    (python app.py, default http://127.0.0.1:8000; override with BROKER_API).
//  - `npm run build`: a static export in out/, which app.py serves itself, so the
//    demonstration still needs only `python app.py` once it is built.
//
// The dev server and the build use separate folders (.next-dev and .next). If they
// shared one, running a build while `npm run dev` is open would delete the chunks the
// dev server is using ("Cannot find module './897.js'"), and the dev server's files
// would break the build ("Cannot find module for page: /_document").
import { fileURLToPath } from "node:url";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants.js";

const api = process.env.BROKER_API ?? "http://127.0.0.1:8000";
// This folder is the app's root. The repo root has its own package-lock.json (git hooks only),
// which would otherwise make Next.js guess the wrong root and warn on every build.
const root = fileURLToPath(new URL(".", import.meta.url));

/** @type {(phase: string) => import('next').NextConfig} */
export default function config(phase) {
  const dev = phase === PHASE_DEVELOPMENT_SERVER;
  return {
    reactStrictMode: true,
    poweredByHeader: false,
    outputFileTracingRoot: root,
    distDir: dev ? ".next-dev" : ".next",
    ...(dev
      ? { async rewrites() { return [{ source: "/api/:path*", destination: `${api}/api/:path*` }]; } }
      : { output: "export", images: { unoptimized: true } }),
  };
}
