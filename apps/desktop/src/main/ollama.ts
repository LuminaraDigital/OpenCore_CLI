/**
 * Ollama lifecycle manager.
 */

import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

import { getEmbeddedOllamaInstaller } from "./paths.js";

const OLLAMA_BASE = process.env.OLLAMA_HOST || "http://127.0.0.1:11434";
const LUMINARA_BRAIN_PREFIX = "luminara-brain";
const INSTALL_URL = "https://ollama.com/download";

const KNOWN_PATHS: Partial<Record<NodeJS.Platform, string[]>> = {
  win32: [
    path.join(process.env.LOCALAPPDATA || "", "Programs", "Ollama", "ollama.exe"),
    path.join(process.env.ProgramFiles || "", "Ollama", "ollama.exe"),
  ],
  darwin: ["/usr/local/bin/ollama", "/opt/homebrew/bin/ollama"],
  linux: ["/usr/local/bin/ollama", "/usr/bin/ollama"],
};

export type OllamaStatus = {
  installed: boolean;
  running: boolean;
  models: string[];
  luminaraBrainInstalled: boolean;
  luminaraBrainModel?: string;
  baseUrl: string;
  binaryPath?: string;
  error?: string;
};

export class OllamaManager {
  private binaryPath: string | null = null;

  detect(): { installed: boolean; binaryPath?: string } {
    const fromPath = process.env.PATH?.split(path.delimiter) || [];
    for (const dir of fromPath) {
      const candidate = path.join(dir, process.platform === "win32" ? "ollama.exe" : "ollama");
      if (fs.existsSync(candidate)) {
        this.binaryPath = candidate;
        return { installed: true, binaryPath: candidate };
      }
    }

    for (const candidate of KNOWN_PATHS[process.platform] || []) {
      if (fs.existsSync(candidate)) {
        this.binaryPath = candidate;
        return { installed: true, binaryPath: candidate };
      }
    }

    return { installed: false };
  }

  async getStatus(): Promise<OllamaStatus> {
    const { installed, binaryPath } = this.detect();
    const models = installed && (await this.ping()) ? await this.listModels() : [];
    const brain = this.pickLuminaraBrain(models);

    return {
      installed,
      running: models.length > 0 || (installed && (await this.ping())),
      models,
      luminaraBrainInstalled: Boolean(brain),
      luminaraBrainModel: brain,
      baseUrl: OLLAMA_BASE.replace(/\/$/, ""),
      binaryPath,
    };
  }

  async ping(): Promise<boolean> {
    try {
      const res = await fetch(`${OLLAMA_BASE}/api/tags`, {
        signal: AbortSignal.timeout(3000),
      });
      return res.ok;
    } catch {
      return false;
    }
  }

  async ensureRunning(): Promise<boolean> {
    if (await this.ping()) return true;

    const { installed, binaryPath } = this.detect();
    if (!installed || !binaryPath) return false;

    spawn(binaryPath, ["serve"], {
      detached: true,
      stdio: "ignore",
      windowsHide: true,
    }).unref();

    for (let i = 0; i < 20; i++) {
      await sleep(500);
      if (await this.ping()) return true;
    }
    return false;
  }

  async listModels(): Promise<string[]> {
    try {
      const res = await fetch(`${OLLAMA_BASE}/api/tags`, {
        signal: AbortSignal.timeout(5000),
      });
      if (!res.ok) return [];
      const data = (await res.json()) as { models?: { name?: string }[] };
      return (data.models || [])
        .map((m) => m.name || "")
        .filter(Boolean);
    } catch {
      return [];
    }
  }

  pickLuminaraBrain(models: string[]): string | undefined {
    const preferred = [
      "luminara-brain-fast",
      "luminara-brain-balanced",
      "luminara-brain-best",
    ];
    for (const tag of preferred) {
      const hit = models.find((m) => m === tag || m.startsWith(`${tag}:`));
      if (hit) return hit;
    }
    return models.find((m) => m.includes(LUMINARA_BRAIN_PREFIX));
  }

  async checkLuminaraBrain(): Promise<{ installed: boolean; model?: string }> {
    const models = (await this.ping()) ? await this.listModels() : [];
    const model = this.pickLuminaraBrain(models);
    return { installed: Boolean(model), model };
  }

  async pullModel(tag: string): Promise<{ success: boolean; model?: string; error?: string }> {
    await this.ensureRunning();
    const { installed, binaryPath } = this.detect();
    if (!installed || !binaryPath) {
      return { success: false, error: "Ollama is not installed" };
    }

    return new Promise((resolve) => {
      const proc = spawn(binaryPath, ["pull", tag], {
        stdio: ["ignore", "pipe", "pipe"],
        windowsHide: true,
      });
      let stderr = "";
      proc.stderr?.on("data", (c) => {
        stderr += c.toString();
      });
      proc.on("close", (code) => {
        if (code === 0) {
          resolve({ success: true, model: tag });
        } else {
          resolve({ success: false, error: stderr || `ollama pull exited ${code}` });
        }
      });
    });
  }

  getInstallUrl(): string {
    return INSTALL_URL;
  }

  hasEmbeddedInstaller(): boolean {
    return Boolean(getEmbeddedOllamaInstaller());
  }

  /**
   * Run the bundled OllamaSetup.exe (Windows, production builds).
   * Inno Setup silent flags — no browser download on first run.
   */
  async installFromEmbedded(): Promise<{ success: boolean; error?: string }> {
    const installer = getEmbeddedOllamaInstaller();
    if (!installer) {
      return { success: false, error: "Embedded Ollama installer not found" };
    }

    return new Promise((resolve) => {
      const proc = spawn(
        installer,
        ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
        {
          stdio: "ignore",
          windowsHide: true,
        }
      );
      proc.on("error", (err) => {
        resolve({ success: false, error: err.message });
      });
      proc.on("close", async (code) => {
        if (code !== 0) {
          resolve({
            success: false,
            error: `Ollama installer exited with code ${code}`,
          });
          return;
        }
        await sleep(3000);
        const detected = this.detect();
        resolve({ success: detected.installed });
      });
    });
  }

  tierToModel(tier: "fast" | "balanced" | "best"): string {
    return `luminara-brain-${tier}`;
  }
}

function sleep(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms));
}
