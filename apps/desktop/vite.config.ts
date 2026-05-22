import { existsSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/** Windows: full deps may live in %LOCALAPPDATA%\\luminara-desktop-nm when electron is file-locked. */
function externalNmRoot(): string | null {
  const bases = [
    process.env.LUMINARA_NODE_MODULES,
    process.env.LOCALAPPDATA
      ? path.join(process.env.LOCALAPPDATA, "luminara-desktop-nm")
      : null,
  ].filter((b): b is string => Boolean(b));
  for (const base of bases) {
    const nm = path.join(base, "node_modules");
    if (existsSync(path.join(nm, "vite", "package.json"))) {
      return nm;
    }
  }
  return null;
}

function nmRequire() {
  const localVite = path.join(__dirname, "node_modules", "vite", "package.json");
  if (existsSync(localVite)) {
    return createRequire(localVite);
  }
  const ext = externalNmRoot();
  if (ext) {
    return createRequire(path.join(ext, "vite", "package.json"));
  }
  throw new Error(
    "Vite not found. Run: cd apps/desktop && npm install (close Luminara if EBUSY), or refresh %LOCALAPPDATA%\\luminara-desktop-nm"
  );
}

const req = nmRequire();
const react = req("@vitejs/plugin-react").default as typeof import("@vitejs/plugin-react").default;
const { defineConfig } = req("vite") as typeof import("vite");

function depAlias(pkg: string): Record<string, string> {
  const localPkg = path.join(__dirname, "node_modules", pkg, "package.json");
  if (existsSync(localPkg)) {
    return {};
  }
  const ext = externalNmRoot();
  if (ext && existsSync(path.join(ext, pkg, "package.json"))) {
    return { [pkg]: path.join(ext, pkg) };
  }
  return {};
}

export default defineConfig(({ command }) => ({
  root: path.join(__dirname, "src/renderer"),
  publicDir: path.join(__dirname, "public"),
  plugins: [react()],
  base: command === "build" ? "./" : "/",
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
  },
  build: {
    outDir: path.join(__dirname, "dist/renderer"),
    emptyOutDir: true,
  },
  resolve: {
    alias: {
      "@shared": path.join(__dirname, "src/shared"),
      "@copilotkit/react-core": path.join(
        __dirname,
        "src/renderer/stubs/copilotkit-react-core.tsx"
      ),
      ...depAlias("react"),
      ...depAlias("react-dom"),
      ...depAlias("recharts"),
    },
  },
}));
