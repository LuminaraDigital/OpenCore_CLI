/**
 * Renderer production build — uses %LOCALAPPDATA%\\luminara-desktop-nm when local
 * node_modules is incomplete (Windows electron EBUSY during npm install).
 */
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..");
const localNm = path.join(root, "node_modules");
const extBase =
  process.env.LUMINARA_NODE_MODULES ||
  (process.env.LOCALAPPDATA
    ? path.join(process.env.LOCALAPPDATA, "luminara-desktop-nm")
    : "");
const extNm = extBase ? path.join(extBase, "node_modules") : "";

function viteBin() {
  const local = path.join(localNm, "vite", "bin", "vite.js");
  if (existsSync(local)) {
    return local;
  }
  const ext = path.join(extNm, "vite", "bin", "vite.js");
  if (existsSync(ext)) {
    return ext;
  }
  throw new Error(
    "vite not found. Close Luminara, then: cd apps/desktop && npm install"
  );
}

const env = { ...process.env };
if (extBase && !env.LUMINARA_NODE_MODULES) {
  env.LUMINARA_NODE_MODULES = extBase;
}

const result = spawnSync(process.execPath, [viteBin(), "build"], {
  cwd: root,
  stdio: "inherit",
  env,
});

process.exit(result.status === 0 ? 0 : result.status ?? 1);
