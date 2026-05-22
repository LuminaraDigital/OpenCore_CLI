/** Ensure the local FastAPI backend on :8742 is up before onboarding API calls. */
export async function ensureLocalBackend(): Promise<void> {
  if (!window.luminara?.backend) {
    throw new Error("Desktop bridge is not ready. Restart Luminara and try again.");
  }
  let status = await window.luminara.backend.getStatus();
  if (status.healthy) return;

  status = await window.luminara.backend.restart();
  if (status.healthy) return;

  await new Promise((r) => setTimeout(r, 1500));
  status = await window.luminara.backend.getStatus();
  if (status.healthy) return;

  throw new Error(
    status.lastError ||
      "Luminara backend did not start. Close and reopen the app, or run luminara doctor from a terminal."
  );
}
