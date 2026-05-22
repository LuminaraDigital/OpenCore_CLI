/**
 * Dev: Vite renderer + compile main/preload + Electron.
 */
import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(__dirname, "..");

const env = {
  ...process.env,
  VITE_DEV_SERVER_PORT: "5173",
  LUMINARA_HOME:
    process.env.LUMINARA_HOME ||
    path.join(process.env.USERPROFILE || process.env.HOME || "", ".luminara"),
};

/** When set, use external node_modules (avoids Windows EBUSY on in-repo electron). */
const nmRoot = process.env.LUMINARA_NODE_MODULES
  ? path.resolve(process.env.LUMINARA_NODE_MODULES)
  : null;

function run(cmd, args, opts = {}) {
  return spawn(cmd, args, {
    cwd: root,
    env,
    stdio: "inherit",
    shell: process.platform === "win32",
    ...opts,
  });
}

function runTool(tool, args, opts = {}) {
  if (!nmRoot) return run("npx", [tool, ...args], opts);
  const bins = {
    tsc: "typescript/bin/tsc",
    vite: "vite/bin/vite.js",
    "wait-on": "wait-on/bin/wait-on",
    electron: "electron/cli.js",
  };
  const rel = bins[tool];
  if (!rel) return run("npx", [tool, ...args], opts);
  const toolEnv = env;
  const extra =
    tool === "tsc" ? ["--typeRoots", path.join(nmRoot, "@types")] : [];
  return spawn(process.execPath, [path.join(nmRoot, rel), ...extra, ...args], {
    cwd: root,
    env: toolEnv,
    stdio: "inherit",
    ...opts,
  });
}

if (nmRoot) console.log(`[dev] node_modules: ${nmRoot}`);

console.log("[dev] Compiling main + preload…");
run("node", ["scripts/ensure-preload-cjs.mjs"]);
const tscMain = runTool("tsc", ["-p", "tsconfig.main.json", "--watch"]);
const tscPreload = runTool("tsc", ["-p", "tsconfig.preload.json", "--watch"]);
const tsc = tscMain;

console.log("[dev] Starting Vite…");
const vite = runTool("vite", []);

const waitOn = runTool("wait-on", [
  "http://127.0.0.1:5173",
  "dist/main/index.js",
  "dist/preload/index.js",
]);

waitOn.on("exit", (code) => {
  if (code !== 0) {
    process.exit(code ?? 1);
  }
  console.log("[dev] Launching Electron…");
  const electron = runTool("electron", ["."]);
  electron.on("exit", (c) => {
    vite.kill();
    tscMain.kill();
    tscPreload.kill();
    process.exit(c ?? 0);
  });
});

process.on("SIGINT", () => process.exit(0));
