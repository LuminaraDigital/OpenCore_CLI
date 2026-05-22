/**
 * FastAPI backend process manager.
 */

import { execSync } from "node:child_process";
import { spawn, type ChildProcess } from "node:child_process";
import fs from "node:fs";
import net from "node:net";
import path from "node:path";

import {
  getBackendDir,
  getLuminaraHome,
  getPackagedBackendBinary,
  getRepoRoot,
} from "./paths.js";
import { buildBackendChildEnv } from "./luminara_env.js";

const DEFAULT_PORT = 8742;
const HEALTH_TIMEOUT_MS = 30_000;
const HEALTH_POLL_MS = 500;
const MAX_RESTARTS = 3;

/** Kill whatever process is listening on our API port (stale dev uvicorn survives app restart). */
function killListenerOnPort(port: number): void {
  try {
    if (process.platform === "win32") {
      const out = execSync(`netstat -ano | findstr ":${port}" | findstr LISTENING`, {
        encoding: "utf8",
        windowsHide: true,
      });
      const pids = new Set<number>();
      for (const line of out.split(/\r?\n/)) {
        const parts = line.trim().split(/\s+/);
        const pid = Number(parts[parts.length - 1]);
        if (pid > 0) pids.add(pid);
      }
      for (const pid of pids) {
        try {
          execSync(`taskkill /PID ${pid} /F /T`, { windowsHide: true });
        } catch {
          /* already gone */
        }
      }
      return;
    }
    execSync(`lsof -ti :${port} | xargs kill -9 2>/dev/null`, {
      encoding: "utf8",
      shell: "/bin/bash",
    });
  } catch {
    /* nothing listening */
  }
}

export class BackendManager {
  private process: ChildProcess | null = null;
  private port = DEFAULT_PORT;
  private restartCount = 0;
  private shuttingDown = false;
  private lastError: string | undefined;

  getPort(): number {
    return this.port;
  }

  getUrl(): string {
    return `http://127.0.0.1:${this.port}`;
  }

  async isPortBound(port = this.port): Promise<boolean> {
    return new Promise((resolve) => {
      const server = net.createServer();
      server.once("error", () => resolve(true));
      server.once("listening", () => {
        server.close(() => resolve(false));
      });
      server.listen(port, "127.0.0.1");
    });
  }

  async getPortStatus(): Promise<{ port: number; bound: boolean }> {
    const bound = await this.isPortBound();
    return { port: this.port, bound };
  }

  async spawn(): Promise<void> {
    if (this.process) {
      return;
    }

    const bound = await this.isPortBound();
    if (bound) {
      // Another instance may already serve the API (dev workflow).
      this.lastError = undefined;
      return;
    }

    const home = getLuminaraHome();
    const packaged = getPackagedBackendBinary();
    let jwtSecret = process.env.LUMINARA_JWT_SECRET;
    if (!jwtSecret) {
      try {
        const { getOrCreateJwtSecret } = await import("./auth/jwt-secret.js");
        jwtSecret = getOrCreateJwtSecret();
      } catch {
        jwtSecret = undefined;
      }
    }

    const env = buildBackendChildEnv({
      ...process.env,
      LUMINARA_HOME: home,
      HERMES_HOME: home,
      PYTHONUNBUFFERED: "1",
      ...(jwtSecret ? { LUMINARA_JWT_SECRET: jwtSecret } : {}),
    });

    if (packaged) {
      if (!fs.existsSync(packaged)) {
        this.lastError =
          "Packaged backend binary missing. Reinstall Luminara or run from source.";
        return;
      }
      this.process = spawn(packaged, [], {
        env: {
          ...env,
          LUMINARA_BACKEND_PORT: String(this.port),
        },
        stdio: ["ignore", "pipe", "pipe"],
        windowsHide: true,
      });
    } else {
      const repoRoot = getRepoRoot();
      const backendDir = getBackendDir();
      const python = process.env.LUMINARA_PYTHON || "python";

      this.process = spawn(
        python,
        [
          "-m",
          "uvicorn",
          "app.main:app",
          "--host",
          "127.0.0.1",
          "--port",
          String(this.port),
          "--log-level",
          "info",
        ],
        {
          cwd: backendDir,
          env: {
            ...env,
            PYTHONPATH: [backendDir, repoRoot].join(path.delimiter),
          },
          stdio: ["ignore", "pipe", "pipe"],
          windowsHide: true,
        }
      );
    }

    this.process.stdout?.on("data", (chunk: Buffer) => {
      console.log("[backend]", chunk.toString().trimEnd());
    });
    this.process.stderr?.on("data", (chunk: Buffer) => {
      console.error("[backend]", chunk.toString().trimEnd());
    });

    this.process.on("exit", (code, signal) => {
      console.warn(`[backend] exited code=${code} signal=${signal}`);
      this.process = null;
      if (!this.shuttingDown && this.restartCount < MAX_RESTARTS) {
        this.restartCount += 1;
        void this.monitor();
      }
    });
  }

  async waitForHealth(timeoutMs = HEALTH_TIMEOUT_MS): Promise<boolean> {
    const deadline = Date.now() + timeoutMs;
    const url = `${this.getUrl()}/health`;

    while (Date.now() < deadline) {
      try {
        const res = await fetch(url, { signal: AbortSignal.timeout(2000) });
        if (res.ok) {
          this.lastError = undefined;
          return true;
        }
      } catch {
        // keep polling
      }
      await sleep(HEALTH_POLL_MS);
    }

    this.lastError = `Health check timed out after ${timeoutMs}ms`;
    return false;
  }

  async monitor(): Promise<void> {
    if (this.shuttingDown) return;
    await sleep(1000);
    if (this.process) return;

    const healthy = await this.pingHealth();
    if (healthy) return;

    if (this.restartCount >= MAX_RESTARTS) {
      this.lastError = `Backend failed after ${MAX_RESTARTS} restarts`;
      return;
    }

    console.log(`[backend] restarting (${this.restartCount + 1}/${MAX_RESTARTS})`);
    this.restartCount += 1;
    await this.spawn();
    await this.waitForHealth();
  }

  async pingHealth(): Promise<boolean> {
    try {
      const res = await fetch(`${this.getUrl()}/health`, {
        signal: AbortSignal.timeout(2000),
      });
      return res.ok;
    } catch {
      return false;
    }
  }

  async shutdown(): Promise<void> {
    this.shuttingDown = true;
    if (!this.process) {
      killListenerOnPort(this.port);
      return;
    }

    const proc = this.process;
    return new Promise((resolve) => {
      const killTimer = setTimeout(() => {
        proc.kill("SIGKILL");
        resolve();
      }, 5000);

      proc.once("exit", () => {
        clearTimeout(killTimer);
        this.process = null;
        resolve();
      });

      if (process.platform === "win32") {
        spawn("taskkill", ["/pid", String(proc.pid), "/f", "/t"], {
          windowsHide: true,
        });
      } else {
        proc.kill("SIGTERM");
      }
    });
  }

  async restart(): Promise<BackendStatus> {
    await this.shutdown();
    killListenerOnPort(this.port);
    await sleep(500);
    this.shuttingDown = false;
    this.restartCount = 0;
    this.process = null;
    await this.spawn();
    const healthy = await this.waitForHealth();
    return this.getStatus(healthy);
  }

  getStatus(healthy?: boolean): BackendStatus {
    const ok = healthy ?? false;
    return {
      running: Boolean(this.process) || ok,
      healthy: ok,
      port: this.port,
      url: this.getUrl(),
      retries: this.restartCount,
      lastError: this.lastError,
    };
  }

  async start(): Promise<BackendStatus> {
    await this.spawn();
    const healthy = await this.waitForHealth();
    if (!healthy && !(await this.isPortBound())) {
      return this.getStatus(false);
    }
    // Port bound externally — treat as healthy if /health responds.
    const ok = healthy || (await this.pingHealth());
    return this.getStatus(ok);
  }
}

function sleep(ms: number): Promise<void> {
  return new Promise((r) => setTimeout(r, ms));
}

export type BackendStatus = {
  running: boolean;
  healthy: boolean;
  port: number;
  url: string;
  retries: number;
  lastError?: string;
};
