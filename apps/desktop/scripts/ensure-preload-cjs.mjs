/** Ensure Electron treats compiled preload as CommonJS (parent package.json has "type":"module"). */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "dist", "preload");
fs.mkdirSync(dir, { recursive: true });
fs.writeFileSync(
  path.join(dir, "package.json"),
  JSON.stringify({ type: "commonjs" }, null, 2),
  "utf-8"
);
