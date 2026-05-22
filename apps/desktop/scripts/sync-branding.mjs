/**
 * Sync Luminara icons from repo build-resources into apps/desktop/public + build-resources.
 * Run: node scripts/sync-branding.mjs
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const desktopRoot = path.join(__dirname, "..");
const repoRoot = path.resolve(desktopRoot, "..", "..");
const srcIcon = path.join(repoRoot, "build-resources", "icons", "icon.png");
const srcIco = path.join(repoRoot, "build-resources", "icons", "icon.ico");
const publicDir = path.join(desktopRoot, "public");
const buildDir = path.join(desktopRoot, "build");
const ebIcons = path.join(desktopRoot, "build-resources", "icons");

if (!fs.existsSync(srcIcon)) {
  console.error("Missing", srcIcon);
  process.exit(1);
}

for (const dir of [publicDir, buildDir, ebIcons]) {
  fs.mkdirSync(dir, { recursive: true });
}

const py = `import shutil
from pathlib import Path
from PIL import Image

src = Path(r"${srcIcon.replace(/\\/g, "\\\\")}")
public = Path(r"${publicDir.replace(/\\/g, "\\\\")}")
build = Path(r"${buildDir.replace(/\\/g, "\\\\")}")

img = Image.open(src).convert("RGBA")
w, h = img.size
side = min(w, h)
left = (w - side) // 2
top = (h - side) // 2
square = img.crop((left, top, left + side, top + side))

def save(size, name):
    out = square.resize((size, size), Image.Resampling.LANCZOS)
    out.save(public / name, format="PNG", optimize=True)

square.resize((512, 512), Image.Resampling.LANCZOS).save(
    build / "icon.png", format="PNG", optimize=True
)

save(512, "logo.png")
save(192, "logo-mark.png")
save(32, "favicon-32.png")
save(16, "favicon-16.png")
save(180, "apple-touch-icon.png")

ico_sizes = [16, 32, 48, 64, 128, 256]
ico_images = [square.resize((s, s), Image.Resampling.LANCZOS) for s in ico_sizes]
ico_path = public / "favicon.ico"
ico_images[0].save(
    ico_path,
    format="ICO",
    sizes=[(s, s) for s in ico_sizes],
    append_images=ico_images[1:],
)
for dest in (
    build / "icon.ico",
    Path(r"${ebIcons.replace(/\\/g, "\\\\")}") / "icon.ico",
    Path(r"${path.join(repoRoot, "build-resources", "icons").replace(/\\/g, "\\\\")}") / "icon.ico",
):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ico_path, dest)
out_png = Path(r"${ebIcons.replace(/\\/g, "\\\\")}") / "icon.png"
shutil.copy2(public / "logo.png", out_png)
print("generated", public)
`;

const pyCmd = process.platform === "win32" ? "python" : "python3";
const r = spawnSync(pyCmd, ["-c", py], { stdio: "inherit", encoding: "utf8" });
if (r.status !== 0) {
  console.error("Pillow required: pip install pillow");
  process.exit(r.status ?? 1);
}

fs.copyFileSync(srcIcon, path.join(ebIcons, "icon.png"));
const repoIcons = path.join(repoRoot, "build-resources", "icons");
fs.mkdirSync(repoIcons, { recursive: true });
fs.copyFileSync(path.join(publicDir, "favicon.ico"), path.join(repoIcons, "icon.ico"));
fs.copyFileSync(path.join(publicDir, "logo.png"), path.join(repoIcons, "icon.png"));

console.log("[sync-branding] OK -> public/, build/, build-resources/icons/");
