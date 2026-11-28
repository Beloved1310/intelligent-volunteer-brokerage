// Two ways to run the interface, one engine.
//  - `npm run dev`: Next serves the pages and forwards /api/* to the Python service
//    (python app.py, default http://127.0.0.1:8000; override with BROKER_API).
//  - `npm run build`: a static export in out/, which app.py serves itself, so the
//    demonstration still needs only `python app.py` once it is built.
const isDev = process.env.NODE_ENV !== "production";
const api = process.env.BROKER_API ?? "http://127.0.0.1:8000";

/** @type {import('next').NextConfig} */
const config = {
  reactStrictMode: true,
  poweredByHeader: false,
  ...(isDev
    ? { async rewrites() { return [{ source: "/api/:path*", destination: `${api}/api/:path*` }]; } }
    : { output: "export", images: { unoptimized: true } }),
};

export default config;
