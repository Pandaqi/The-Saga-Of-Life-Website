// Copy the browser bundle of @pandaqi/pq-webprint into the Hugo theme assets.
// Run after `npm install` (or `bun install`):
//   npm run vendor:webprint
import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const pkg = resolve(root, "node_modules", "@pandaqi", "pq-webprint");
const out = resolve(root, "themes", "sagaoflife", "assets", "vendor", "pq-webprint");

mkdirSync(out, { recursive: true });
copyFileSync(resolve(pkg, "dist", "pq-webprint.global.js"), resolve(out, "pq-webprint.global.js"));
copyFileSync(resolve(pkg, "LICENSE.md"), resolve(out, "LICENSE.md"));
console.log("Vendored @pandaqi/pq-webprint into", out);
